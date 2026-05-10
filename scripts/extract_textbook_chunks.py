#!/usr/bin/env python3
"""Extract local textbook PDFs into page-aware JSONL chunks.

This is a pre-race utility for the ZJU AI x health hackathon. It avoids
re-parsing large PDFs during the 5-hour contest and preserves book/page
metadata for citation-backed RAG.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError as exc:  # pragma: no cover - runtime environment check
    raise SystemExit("Missing dependency: install pypdf first.") from exc


def normalize_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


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


def parse_include_books(value: str) -> list[str]:
    return [part.strip() for part in re.split(r"[,，]", value or "") if part.strip()]


def filter_pdfs(pdfs: list[Path], include_books: list[str]) -> list[Path]:
    if not include_books:
        return pdfs
    selected = [
        pdf for pdf in pdfs
        if any(token in pdf.stem or token in pdf.name for token in include_books)
    ]
    if not selected:
        raise SystemExit(f"No PDFs matched --include-books={','.join(include_books)}")
    return selected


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


def extract_pdf(pdf_path: Path, chunk_size: int, overlap: int, limit_pages: int = 0) -> tuple[list[dict], dict]:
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

    for page_index, page in enumerate(pages, start=1):
        try:
            text = normalize_text(page.extract_text() or "")
        except Exception as exc:  # keep processing other pages
            text = ""
            page_errors.append({"page": page_index, "error": str(exc)[:240]})
            print(f"[warn] extract failed: {pdf_path.name} page {page_index}: {exc}", file=sys.stderr)

        if text:
            extracted_pages += 1
        else:
            empty_pages += 1

        for chunk_index, chunk in enumerate(chunk_text(text, chunk_size, overlap)):
            records.append(
                {
                    "id": stable_id(pdf_path.stem, page_index, chunk_index, chunk),
                    "book": pdf_path.stem,
                    "file": str(pdf_path),
                    "page": page_index,
                    "chunk_index": chunk_index,
                    "text": chunk,
                    "char_count": len(chunk),
                }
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
        "chunks": len(records),
    }
    return records, stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="textbooks", help="Directory containing PDF textbooks.")
    parser.add_argument("--out", default="data/textbook_chunks.jsonl", help="Output JSONL path.")
    parser.add_argument("--manifest", default="data/textbook_manifest.json", help="Output manifest JSON path.")
    parser.add_argument("--chunk-size", type=int, default=900)
    parser.add_argument("--overlap", type=int, default=120)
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
    pdfs = filter_pdfs(sorted(input_dir.glob("*.pdf")), include_books)
    if not pdfs:
        raise SystemExit(f"No PDFs found in {input_dir}")

    out_path = Path(args.out)
    manifest_path = Path(args.manifest)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    all_stats = []
    total_chunks = 0

    with out_path.open("w", encoding="utf-8") as out:
        for pdf in pdfs:
            records, stats = extract_pdf(pdf, args.chunk_size, args.overlap, args.limit_pages)
            if args.limit_pages:
                stats["limit_pages"] = args.limit_pages
            for record in records:
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
            total_chunks += len(records)
            all_stats.append(stats)
            print(f"[ok] {pdf.name}: pages={stats['pages']} processed={stats['processed_pages']} chunks={len(records)}")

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
