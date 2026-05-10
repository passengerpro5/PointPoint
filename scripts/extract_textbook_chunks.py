#!/usr/bin/env python3
"""Extract local textbook files into page-aware JSONL chunks.

This is a pre-race utility for the ZJU AI x health hackathon. It avoids
re-parsing large textbooks during the 5-hour contest and preserves book/page
metadata for citation-backed RAG.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

try:
    from pypdf import PdfReader
except ImportError as exc:  # pragma: no cover - runtime environment check
    raise SystemExit("Missing dependency: install pypdf first.") from exc

DEFAULT_CHUNK_SIZE = 700
DEFAULT_CHUNK_OVERLAP = 80
SUPPORTED_TEXTBOOK_EXTENSIONS = {".pdf", ".txt", ".md", ".docx", ".csv", ".xlsx", ".xls"}
CHAPTER_PATTERNS = (
    re.compile(r"^\s*(第[一二三四五六七八九十百千万\d]+[章节篇][^\n。；;]{0,42})\s*$"),
    re.compile(r"^\s*((?:Chapter|CHAPTER)\s+\d+[^\n]{0,42})\s*$"),
    re.compile(r"^\s*(\d+(?:\.\d+){0,3}\s+[^\n]{2,42})\s*$"),
)
FIGURE_CAPTION_RE = re.compile(r"^\s*(图|表|Fig\.?|Figure|Table)\s*[\d一二三四五六七八九十IVXivx][\w.\-—－:：、 ]{0,80}")
MOSTLY_NUMERIC_RE = re.compile(r"^[\s\d.,，。:：;%％+\-–—/()（）\[\]<>≤≥=×xX]+$")
CELL_REF_RE = re.compile(r"([A-Z]+)(\d+)")


def normalize_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_line(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    parsed = int(value)
    if parsed < 0:
        raise SystemExit(f"{name} must be >= 0, got {parsed}")
    return parsed


def stable_id(book: str, page: int, chunk_index: int, text: str) -> str:
    raw = f"{book}|{page}|{chunk_index}|{text[:120]}".encode("utf-8", "ignore")
    return hashlib.sha1(raw).hexdigest()[:16]


def stable_record_id(book: str, page: int, chunk_index: int, text: str, source: str = "") -> str:
    raw = f"{source}|{book}|{page}|{chunk_index}|{text[:120]}".encode("utf-8", "ignore")
    return hashlib.sha1(raw).hexdigest()[:16]


def parse_include_books(value: str) -> list[str]:
    return [part.strip() for part in re.split(r"[,，]", value or "") if part.strip()]


def filter_textbook_files(files: list[Path], include_books: list[str]) -> list[Path]:
    if not include_books:
        return files
    selected = [
        path for path in files
        if any(token in path.stem or token in path.name for token in include_books)
    ]
    if not selected:
        raise SystemExit(f"No textbook files matched --include-books={','.join(include_books)}")
    return selected


def filter_pdfs(pdfs: list[Path], include_books: list[str]) -> list[Path]:
    return filter_textbook_files(pdfs, include_books)


def parser_status(total_pages: int, processed_pages: int, page_error_count: int, chunks: int) -> str:
    limited = processed_pages < total_pages
    if page_error_count and limited:
        return "limited_with_page_errors"
    if page_error_count:
        return "succeeded_with_page_errors"
    if limited:
        return "limited"
    if chunks == 0:
        return "no_extractable_text"
    return "succeeded"


def split_lines(text: str) -> list[str]:
    return [normalize_line(line) for line in (text or "").splitlines() if normalize_line(line)]


def detect_repeated_margins(page_lines: list[list[str]]) -> set[str]:
    if len(page_lines) < 3:
        return set()
    counts: dict[str, int] = {}
    for lines in page_lines:
        candidates = [*lines[:2], *lines[-2:]]
        for line in set(candidates):
            if 3 <= len(line) <= 80:
                counts[line] = counts.get(line, 0) + 1
    threshold = max(3, int(len(page_lines) * 0.35))
    return {line for line, count in counts.items() if count >= threshold}


def chapter_from_line(line: str) -> str | None:
    if len(line) > 64:
        return None
    for pattern in CHAPTER_PATTERNS:
        match = pattern.match(line)
        if match:
            candidate = normalize_line(match.group(1))
            if not MOSTLY_NUMERIC_RE.fullmatch(candidate):
                return candidate[:60]
    return None


def classify_noise_line(line: str) -> str | None:
    compact = normalize_line(line)
    if not compact:
        return "empty"
    if FIGURE_CAPTION_RE.match(compact):
        return "figure_or_table_caption"
    if len(compact) >= 12 and MOSTLY_NUMERIC_RE.fullmatch(compact):
        return "numeric_table_noise"
    tokens = re.split(r"\s+", compact)
    numeric_tokens = sum(1 for token in tokens if re.search(r"\d", token))
    if len(tokens) >= 6 and numeric_tokens / max(1, len(tokens)) >= 0.72:
        return "numeric_table_noise"
    if compact.count("|") >= 3 or compact.count("\t") >= 3:
        return "table_noise"
    return None


def clean_pdf_page_lines(lines: list[str], repeated_margins: set[str], current_chapter: str) -> tuple[str, str, dict[str, int], list[str]]:
    kept: list[str] = []
    annotations: list[str] = []
    counts = {
        "headers_footers_removed": 0,
        "table_noise_removed": 0,
        "figure_table_captions_marked": 0,
    }
    chapter = current_chapter
    for line in lines:
        if line in repeated_margins:
            counts["headers_footers_removed"] += 1
            continue
        detected_chapter = chapter_from_line(line)
        if detected_chapter:
            chapter = detected_chapter
            kept.append(line)
            continue
        noise = classify_noise_line(line)
        if noise == "figure_or_table_caption":
            counts["figure_table_captions_marked"] += 1
            annotations.append(f"figure_or_table_caption:{line[:80]}")
            kept.append(f"[图表说明] {line}")
            continue
        if noise in {"numeric_table_noise", "table_noise"}:
            counts["table_noise_removed"] += 1
            annotations.append(f"{noise}:{line[:80]}")
            continue
        kept.append(line)
    return normalize_text("\n".join(kept)), chapter, counts, annotations[:8]


def make_chunk_records(
    *,
    title: str,
    file_path: Path,
    page: int,
    text: str,
    chunk_size: int,
    overlap: int,
    chunk_start: int = 0,
    chapter: str = "未识别章节",
    content_type: str = "text",
    parser: str,
    annotations: list[str] | None = None,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for offset, chunk in enumerate(chunk_text(text, chunk_size, overlap)):
        chunk_index = chunk_start + offset
        records.append(
            {
                "id": stable_record_id(title, page, chunk_index, chunk, str(file_path)),
                "book": title,
                "file": str(file_path),
                "page": page,
                "chunk_index": chunk_index,
                "chapter": chapter,
                "content_type": content_type,
                "parser": parser,
                "text": chunk,
                "char_count": len(chunk),
                "parser_annotations": annotations or [],
            }
        )
    return records


def extract_pdf(pdf_path: Path, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP, limit_pages: int = 0) -> tuple[list[dict], dict]:
    try:
        reader = PdfReader(str(pdf_path))
    except Exception as exc:
        raise RuntimeError(
            f"Cannot open PDF {pdf_path.name}: {exc}. The file may be corrupt, encrypted, or too large for pypdf."
        ) from exc

    records: list[dict] = []
    extracted_pages = 0
    empty_pages = 0
    total_pages = len(reader.pages)
    configured_limit = max(0, int(limit_pages or 0))
    processed_pages = min(total_pages, configured_limit) if configured_limit else total_pages
    pages = reader.pages[:processed_pages]
    page_errors: list[dict[str, object]] = []
    raw_page_text: list[str] = []

    for page_index, page in enumerate(pages, start=1):
        try:
            text = normalize_text(page.extract_text() or "")
        except Exception as exc:  # keep processing other pages
            text = ""
            page_errors.append({"page": page_index, "error": str(exc)[:240]})
            print(f"[warn] extract failed: {pdf_path.name} page {page_index}: {exc}", file=sys.stderr)
        raw_page_text.append(text)

    raw_page_lines = [split_lines(text) for text in raw_page_text]
    repeated_margins = detect_repeated_margins(raw_page_lines)
    chapter = "未识别章节"
    skipped_noise_counts = {
        "headers_footers_removed": 0,
        "table_noise_removed": 0,
        "figure_table_captions_marked": 0,
    }

    for page_index, lines in enumerate(raw_page_lines, start=1):
        text, chapter, page_noise_counts, annotations = clean_pdf_page_lines(lines, repeated_margins, chapter)
        for key, value in page_noise_counts.items():
            skipped_noise_counts[key] = skipped_noise_counts.get(key, 0) + value

        if text:
            extracted_pages += 1
        else:
            empty_pages += 1

        records.extend(
            make_chunk_records(
                title=pdf_path.stem,
                file_path=pdf_path,
                page=page_index,
                text=text,
                chunk_size=chunk_size,
                overlap=overlap,
                chapter=chapter,
                parser="pypdf",
                annotations=annotations,
            )
        )

    stats = {
        "book": pdf_path.stem,
        "file": str(pdf_path),
        "pages": total_pages,
        "processed_pages": processed_pages,
        "extracted_pages": extracted_pages,
        "empty_pages": empty_pages,
        "skipped_pages": max(total_pages - processed_pages, 0),
        "page_limit": configured_limit or None,
        "parser": "pypdf",
        "parser_status": parser_status(total_pages, processed_pages, len(page_errors), len(records)),
        "page_error_count": len(page_errors),
        "page_errors": page_errors[:5],
        "chapter_count": len({record.get("chapter") for record in records if record.get("chapter") and record.get("chapter") != "未识别章节"}),
        "skipped_noise": skipped_noise_counts,
        "repeated_margin_lines": len(repeated_margins),
        "chunks": len(records),
    }
    return records, stats


def extract_plain_text_file(
    path: Path,
    title: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
    parser_name: str = "plain_text",
) -> tuple[list[dict], dict]:
    book = title or path.stem
    text = normalize_text(path.read_text(encoding="utf-8", errors="ignore"))
    chapter = "未识别章节"
    for line in split_lines(text):
        detected = chapter_from_line(line)
        if detected:
            chapter = detected
            break
    records = make_chunk_records(
        title=book,
        file_path=path,
        page=1,
        text=text,
        chunk_size=chunk_size,
        overlap=overlap,
        chapter=chapter,
        parser=parser_name,
    )
    stats = {
        "book": book,
        "file": str(path),
        "pages": 1,
        "processed_pages": 1,
        "extracted_pages": 1 if text else 0,
        "empty_pages": 0 if text else 1,
        "skipped_pages": 0,
        "parser": parser_name,
        "parser_status": "succeeded" if records else "no_extractable_text",
        "chapter_count": 1 if chapter != "未识别章节" else 0,
        "chunks": len(records),
    }
    return records, stats


def read_csv_rows(path: Path) -> list[list[str]]:
    raw = path.read_text(encoding="utf-8-sig", errors="ignore")
    sample = raw[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;，")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(raw.splitlines(), dialect)
    return [[normalize_line(cell) for cell in row] for row in reader if any(normalize_line(cell) for cell in row)]


def tabular_rows_to_text(rows: list[list[str]], *, sheet_name: str = "") -> str:
    if not rows:
        return ""
    header = rows[0]
    header_like = len(header) >= 2 and sum(1 for cell in header if cell and not re.fullmatch(r"[\d.]+", cell)) >= 2
    lines = [f"工作表：{sheet_name}"] if sheet_name else []
    data_rows = rows[1:] if header_like else rows
    for row_index, row in enumerate(data_rows, start=2 if header_like else 1):
        cells = [cell for cell in row if cell]
        if not cells:
            continue
        if header_like:
            pairs = []
            for index, value in enumerate(row):
                if not value:
                    continue
                key = header[index] if index < len(header) and header[index] else f"列{index + 1}"
                pairs.append(f"{key}: {value}")
            line = f"第{row_index}行 " + "；".join(pairs)
        else:
            line = f"第{row_index}行 " + "；".join(cells)
        lines.append(line)
    return normalize_text("\n".join(lines))


def extract_csv_file(
    path: Path,
    title: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> tuple[list[dict], dict]:
    book = title or path.stem
    rows = read_csv_rows(path)
    text = tabular_rows_to_text(rows)
    records = make_chunk_records(
        title=book,
        file_path=path,
        page=1,
        text=text,
        chunk_size=chunk_size,
        overlap=overlap,
        chapter="表格数据",
        content_type="table_text",
        parser="csv",
        annotations=["tabular_source:csv"],
    )
    stats = {
        "book": book,
        "file": str(path),
        "pages": 1,
        "processed_pages": 1,
        "extracted_pages": 1 if text else 0,
        "empty_pages": 0 if text else 1,
        "skipped_pages": 0,
        "rows": len(rows),
        "parser": "csv",
        "parser_status": "succeeded" if records else "no_extractable_text",
        "chapter_count": 1 if records else 0,
        "chunks": len(records),
    }
    return records, stats


def extract_docx_file(
    path: Path,
    title: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> tuple[list[dict], dict]:
    book = title or path.stem
    try:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Cannot read DOCX text: {path.name}") from exc

    root = ElementTree.fromstring(xml)
    text = normalize_text("\n".join(node.text for node in root.iter() if node.tag.endswith("}t") and node.text))
    chapter = "未识别章节"
    for line in split_lines(text):
        detected = chapter_from_line(line)
        if detected:
            chapter = detected
            break
    records = make_chunk_records(
        title=book,
        file_path=path,
        page=1,
        text=text,
        chunk_size=chunk_size,
        overlap=overlap,
        chapter=chapter,
        parser="docx_xml",
    )
    stats = {
        "book": book,
        "file": str(path),
        "pages": 1,
        "processed_pages": 1,
        "extracted_pages": 1 if text else 0,
        "empty_pages": 0 if text else 1,
        "skipped_pages": 0,
        "parser": "docx_xml",
        "parser_status": "succeeded" if records else "no_extractable_text",
        "chapter_count": 1 if chapter != "未识别章节" else 0,
        "chunks": len(records),
    }
    return records, stats


def xml_text(node: ElementTree.Element) -> str:
    return "".join(node.itertext())


def xlsx_shared_strings(archive: zipfile.ZipFile) -> list[str]:
    try:
        xml = archive.read("xl/sharedStrings.xml")
    except KeyError:
        return []
    root = ElementTree.fromstring(xml)
    return [normalize_line(xml_text(item)) for item in root.iter() if item.tag.endswith("}si")]


def xlsx_sheet_paths(archive: zipfile.ZipFile) -> list[tuple[str, str]]:
    workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
    rels: dict[str, str] = {}
    try:
        rel_root = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        for rel in rel_root:
            rel_id = rel.attrib.get("Id")
            target = rel.attrib.get("Target", "")
            if rel_id and target:
                rels[rel_id] = "xl/" + target.lstrip("/")
    except KeyError:
        pass
    output: list[tuple[str, str]] = []
    for sheet in workbook.iter():
        if not sheet.tag.endswith("}sheet"):
            continue
        name = sheet.attrib.get("name") or f"Sheet{len(output) + 1}"
        rel_id = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        target = rels.get(rel_id or "", f"xl/worksheets/sheet{len(output) + 1}.xml")
        output.append((name, target))
    return output


def xlsx_cell_value(cell: ElementTree.Element, shared_strings: list[str]) -> str:
    cell_type = cell.attrib.get("t", "")
    if cell_type == "inlineStr":
        return normalize_line(xml_text(cell))
    value_node = next((child for child in cell if child.tag.endswith("}v")), None)
    if value_node is None or value_node.text is None:
        return ""
    raw = normalize_line(value_node.text)
    if cell_type == "s":
        try:
            return shared_strings[int(raw)]
        except (ValueError, IndexError):
            return raw
    if cell_type == "b":
        return "TRUE" if raw == "1" else "FALSE"
    return raw


def cell_column_index(cell_ref: str) -> int:
    match = CELL_REF_RE.match(cell_ref or "")
    if not match:
        return 0
    letters = match.group(1)
    index = 0
    for char in letters:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return max(0, index - 1)


def read_xlsx_sheets(path: Path) -> list[tuple[str, list[list[str]]]]:
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Cannot read XLSX workbook: {path.name}") from exc
    with archive:
        shared = xlsx_shared_strings(archive)
        sheets: list[tuple[str, list[list[str]]]] = []
        for sheet_name, sheet_path in xlsx_sheet_paths(archive):
            try:
                root = ElementTree.fromstring(archive.read(sheet_path))
            except KeyError:
                continue
            rows: list[list[str]] = []
            for row_node in root.iter():
                if not row_node.tag.endswith("}row"):
                    continue
                values: list[str] = []
                for cell in row_node:
                    if not cell.tag.endswith("}c"):
                        continue
                    col_index = cell_column_index(cell.attrib.get("r", ""))
                    while len(values) <= col_index:
                        values.append("")
                    values[col_index] = xlsx_cell_value(cell, shared)
                if any(values):
                    rows.append(values)
            sheets.append((sheet_name, rows))
        return sheets


def extract_xlsx_file(
    path: Path,
    title: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> tuple[list[dict], dict]:
    book = title or path.stem
    sheets = read_xlsx_sheets(path)
    records: list[dict[str, Any]] = []
    total_rows = 0
    for sheet_index, (sheet_name, rows) in enumerate(sheets, start=1):
        total_rows += len(rows)
        text = tabular_rows_to_text(rows, sheet_name=sheet_name)
        records.extend(
            make_chunk_records(
                title=book,
                file_path=path,
                page=sheet_index,
                text=text,
                chunk_size=chunk_size,
                overlap=overlap,
                chapter=f"工作表：{sheet_name}",
                content_type="table_text",
                parser="xlsx",
                annotations=["tabular_source:xlsx", f"sheet:{sheet_name}"],
            )
        )
    stats = {
        "book": book,
        "file": str(path),
        "pages": len(sheets),
        "processed_pages": len(sheets),
        "extracted_pages": sum(1 for _, rows in sheets if rows),
        "empty_pages": sum(1 for _, rows in sheets if not rows),
        "skipped_pages": 0,
        "sheets": len(sheets),
        "rows": total_rows,
        "parser": "xlsx",
        "parser_status": "succeeded" if records else "no_extractable_text",
        "chapter_count": len(sheets),
        "chunks": len(records),
    }
    return records, stats


def extract_xls_file(
    path: Path,
    title: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> tuple[list[dict], dict]:
    try:
        import xlrd  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ValueError("XLS parsing requires xlrd; install requirements.txt before parsing legacy .xls files.") from exc

    book = title or path.stem
    workbook = xlrd.open_workbook(str(path))
    records: list[dict[str, Any]] = []
    total_rows = 0
    for sheet_index, sheet in enumerate(workbook.sheets(), start=1):
        rows = [[normalize_line(str(sheet.cell_value(r, c))) for c in range(sheet.ncols)] for r in range(sheet.nrows)]
        total_rows += len(rows)
        text = tabular_rows_to_text(rows, sheet_name=sheet.name)
        records.extend(
            make_chunk_records(
                title=book,
                file_path=path,
                page=sheet_index,
                text=text,
                chunk_size=chunk_size,
                overlap=overlap,
                chapter=f"工作表：{sheet.name}",
                content_type="table_text",
                parser="xls_xlrd",
                annotations=["tabular_source:xls", f"sheet:{sheet.name}"],
            )
        )
    stats = {
        "book": book,
        "file": str(path),
        "pages": len(workbook.sheets()),
        "processed_pages": len(workbook.sheets()),
        "extracted_pages": sum(1 for sheet in workbook.sheets() if sheet.nrows),
        "empty_pages": sum(1 for sheet in workbook.sheets() if not sheet.nrows),
        "skipped_pages": 0,
        "sheets": len(workbook.sheets()),
        "rows": total_rows,
        "parser": "xls_xlrd",
        "parser_status": "succeeded" if records else "no_extractable_text",
        "chapter_count": len(workbook.sheets()),
        "chunks": len(records),
    }
    return records, stats


def extract_textbook_file(
    path: Path,
    title: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
    limit_pages: int = 0,
) -> tuple[list[dict], dict]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        records, stats = extract_pdf(path, chunk_size, overlap, limit_pages)
        if title:
            for record in records:
                record["book"] = title
            stats["book"] = title
        return records, stats
    if suffix in {".txt", ".md"}:
        return extract_plain_text_file(path, title, chunk_size, overlap, "plain_text")
    if suffix == ".docx":
        return extract_docx_file(path, title, chunk_size, overlap)
    if suffix == ".csv":
        return extract_csv_file(path, title, chunk_size, overlap)
    if suffix == ".xlsx":
        return extract_xlsx_file(path, title, chunk_size, overlap)
    if suffix == ".xls":
        return extract_xls_file(path, title, chunk_size, overlap)
    raise ValueError(f"Unsupported textbook file extension: {suffix}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="textbooks", help="Directory containing textbook files.")
    parser.add_argument("--out", default="data/textbook_chunks.jsonl", help="Output JSONL path.")
    parser.add_argument("--manifest", default="data/textbook_manifest.json", help="Output manifest JSON path.")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=DEFAULT_CHUNK_OVERLAP)
    parser.add_argument(
        "--limit-pages",
        type=int,
        default=env_int("POINTPOINT_PDF_TEXT_MAX_PAGES", 0),
        help="Maximum pages per PDF. 0 means all pages. Defaults to POINTPOINT_PDF_TEXT_MAX_PAGES or 0.",
    )
    parser.add_argument(
        "--include-books",
        default="",
        help="Comma-separated filename/title filters for this run, e.g. 局部解剖学,病理学.",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    include_books = parse_include_books(args.include_books)
    textbook_files = filter_textbook_files(
        sorted(path for path in input_dir.iterdir() if path.is_file() and path.suffix.lower() in SUPPORTED_TEXTBOOK_EXTENSIONS),
        include_books,
    )
    if not textbook_files:
        raise SystemExit(f"No supported textbook files found in {input_dir}")

    out_path = Path(args.out)
    manifest_path = Path(args.manifest)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    all_stats = []
    total_chunks = 0

    with out_path.open("w", encoding="utf-8") as out:
        for textbook_path in textbook_files:
            records, stats = extract_textbook_file(textbook_path, None, args.chunk_size, args.overlap, args.limit_pages)
            if args.limit_pages:
                stats["limit_pages"] = args.limit_pages
            for record in records:
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
            total_chunks += len(records)
            all_stats.append(stats)
            print(
                f"[ok] {textbook_path.name}: pages={stats['pages']} "
                f"processed={stats['processed_pages']} chunks={len(records)}"
            )

    manifest = {
        "input_dir": str(input_dir),
        "output": str(out_path),
        "include_books": include_books,
        "chunk_size": args.chunk_size,
        "overlap": args.overlap,
        "books": all_stats,
        "total_books": len(all_stats),
        "total_chunks": total_chunks,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[done] wrote {total_chunks} chunks to {out_path}")
    print(f"[done] wrote manifest to {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
