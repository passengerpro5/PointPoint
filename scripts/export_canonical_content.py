#!/usr/bin/env python3
"""Export local textbook chunks into PointPoint canonical content JSONL.

This writes private runtime artifacts only. It does not publish textbook text
to the web bundle.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server.canonical import (
    ARTIFACT_TYPE,
    SCHEMA_VERSION,
    ArtifactVersion,
    CanonicalChunk,
    CanonicalPageElement,
    SourceManifest,
    content_sha1,
    file_sha1,
    now_iso,
    public_dict,
    stable_id,
    validate_jsonl,
    write_jsonl,
)


DEFAULT_MANIFEST = Path("data/textbook_manifest.json")
DEFAULT_CHUNKS = Path("data/textbook_chunks.jsonl")
DEFAULT_OUTPUT = Path("runtime/artifacts/default/canonical_content.jsonl")
CHAPTER_RE = re.compile(r"(第[一二三四五六七八九十百零〇\d]+[章节篇][^\n]{0,40})")
SECTION_RE = re.compile(r"(^|\n)([一二三四五六七八九十]+、[^\n]{2,40})")


def parse_include_books(value: str) -> set[str]:
    return {part.strip() for part in re.split(r"[,，]", value or "") if part.strip()}


def matches_include(book: str, include_books: set[str]) -> bool:
    return not include_books or any(token in book for token in include_books)


def load_manifest(path: Path, include_books: set[str]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    books: dict[str, dict[str, Any]] = {}
    for item in manifest.get("books", []):
        book = str(item.get("book") or "")
        if book and matches_include(book, include_books):
            books[book] = item
    if not books:
        raise SystemExit("No manifest books matched the requested filters.")
    return manifest, books


def source_id_for(book: str, file_path: str) -> str:
    return stable_id(book, file_path, prefix="src-")


def source_record(book: str, item: dict[str, Any]) -> SourceManifest:
    file_path = str(item.get("file") or "")
    source_type = Path(file_path).suffix.lower().lstrip(".") or "unknown"
    return SourceManifest(
        kind="source_manifest",
        source_id=source_id_for(book, file_path),
        title=book,
        file_path=file_path,
        source_type=source_type,
        pages=int(item.get("pages") or 0),
        processed_pages=int(item.get("processed_pages") or 0),
        extracted_pages=int(item.get("extracted_pages") or 0),
        empty_pages=int(item.get("empty_pages") or 0),
        chunks=int(item.get("chunks") or 0),
        metadata={
            key: value
            for key, value in item.items()
            if key
            not in {
                "book",
                "file",
                "pages",
                "processed_pages",
                "extracted_pages",
                "empty_pages",
                "chunks",
            }
        },
    )


def infer_chapter(text: str, fallback: str) -> str:
    chapter_match = CHAPTER_RE.search(text or "")
    if chapter_match:
        return chapter_match.group(1).strip()
    section_match = SECTION_RE.search(text or "")
    if section_match:
        return section_match.group(2).strip()
    return fallback


def load_chunks(path: Path, include_books: set[str], source_by_book: dict[str, dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            raw = json.loads(line)
            book = str(raw.get("book") or "")
            if book not in source_by_book or not matches_include(book, include_books):
                continue
            raw["_line_number"] = line_number
            records.append(raw)
            if limit and len(records) >= limit:
                break
    if not records:
        raise SystemExit("No chunk records matched the requested filters.")
    return records


def build_canonical_records(
    manifest_path: Path,
    chunks_path: Path,
    output_path: Path,
    include_books: set[str],
    limit: int,
) -> list[dict[str, Any]]:
    manifest, book_items = load_manifest(manifest_path, include_books)
    sources = {book: source_record(book, item) for book, item in book_items.items()}
    source_by_book = {book: public_dict(source) for book, source in sources.items()}
    raw_chunks = load_chunks(chunks_path, include_books, source_by_book, limit)

    records: list[dict[str, Any]] = [public_dict(source) for source in sources.values()]
    page_chunks: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    chapter_by_book: dict[str, str] = defaultdict(lambda: "未识别章节")
    canonical_chunks: list[dict[str, Any]] = []

    for raw in raw_chunks:
        book = str(raw["book"])
        source = source_by_book[book]
        page = int(raw.get("page") or 0)
        chunk_index = int(raw.get("chunk_index") or 0)
        original_chunk_id = str(raw.get("id") or stable_id(book, page, chunk_index, raw.get("text", "")))
        text = str(raw.get("text") or "")
        inferred_chapter = infer_chapter(text, chapter_by_book[book])
        chapter_by_book[book] = inferred_chapter
        chunk_id = stable_id(source["source_id"], page, chunk_index, original_chunk_id, prefix="chk-")
        element_id = stable_id(source["source_id"], page, prefix="el-page-")
        provenance = {
            "source": {
                "source_id": source["source_id"],
                "title": source["title"],
                "file_path": source["file_path"],
            },
            "chapter": inferred_chapter,
            "page": page,
            "chunk": {
                "original_chunk_id": original_chunk_id,
                "canonical_chunk_id": chunk_id,
                "chunk_index": chunk_index,
                "line_number": raw.get("_line_number"),
                "char_count": len(text),
            },
            "pipeline": {
                "schema_version": SCHEMA_VERSION,
                "manifest_path": str(manifest_path),
                "chunks_path": str(chunks_path),
            },
        }
        canonical = CanonicalChunk(
            kind="canonical_chunk",
            chunk_id=chunk_id,
            source_id=str(source["source_id"]),
            source_title=str(source["title"]),
            chapter=inferred_chapter,
            page=page,
            chunk_index=chunk_index,
            text=text,
            char_count=len(text),
            content_sha1=content_sha1(text),
            element_ids=[element_id],
            claim_ids=[],
            knowledge_point_ids=[],
            provenance=provenance,
        )
        canonical_record = public_dict(canonical)
        canonical_record["source"] = provenance["source"]
        canonical_record["chunk"] = provenance["chunk"]
        canonical_chunks.append(canonical_record)
        page_chunks[(book, page)].append(canonical_record)

    for (book, page), chunks in sorted(page_chunks.items(), key=lambda item: (item[0][0], item[0][1])):
        source = source_by_book[book]
        chapter = chunks[0]["chapter"] if chunks else "未识别章节"
        page_text = "\n".join(str(chunk["text"]) for chunk in chunks)
        element_id = stable_id(source["source_id"], page, prefix="el-page-")
        provenance = {
            "source": {
                "source_id": source["source_id"],
                "title": source["title"],
                "file_path": source["file_path"],
            },
            "chapter": chapter,
            "page": page,
            "chunk": {
                "chunk_ids": [chunk["chunk"]["original_chunk_id"] for chunk in chunks],
                "canonical_chunk_ids": [chunk["chunk_id"] for chunk in chunks],
            },
            "pipeline": {
                "schema_version": SCHEMA_VERSION,
                "manifest_path": str(manifest_path),
                "chunks_path": str(chunks_path),
            },
        }
        page_element = CanonicalPageElement(
            kind="page_element",
            element_id=element_id,
            source_id=str(source["source_id"]),
            source_title=str(source["title"]),
            chapter=chapter,
            page=page,
            element_type="page_text",
            text=page_text,
            chunk_ids=[chunk["chunk_id"] for chunk in chunks],
            provenance=provenance,
        )
        page_record = public_dict(page_element)
        page_record["source"] = provenance["source"]
        records.append(page_record)

    records.extend(canonical_chunks)
    counts = Counter(str(record["kind"]) for record in records)
    source_hashes = {
        "manifest_sha1": file_sha1(manifest_path),
        "chunks_sha1": file_sha1(chunks_path),
    }
    artifact_version = ArtifactVersion(
        kind="artifact_version",
        artifact_id=stable_id(
            SCHEMA_VERSION,
            manifest_path,
            chunks_path,
            source_hashes["manifest_sha1"],
            source_hashes["chunks_sha1"],
            prefix="art-",
        ),
        artifact_type=ARTIFACT_TYPE,
        version="1",
        schema_version=SCHEMA_VERSION,
        created_at=now_iso(),
        source_manifest_path=str(manifest_path),
        chunks_path=str(chunks_path),
        output_path=str(output_path),
        source_hashes=source_hashes,
        record_count=len(records) + 1,
        counts={**dict(sorted(counts.items())), "artifact_version": 1},
        metadata={
            "input_dir": manifest.get("input_dir"),
            "include_books": sorted(include_books),
            "limit": limit,
            "copyright_boundary": "private_runtime_only",
        },
    )
    records.append(public_dict(artifact_version))
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Input textbook manifest JSON.")
    parser.add_argument("--chunks", default=str(DEFAULT_CHUNKS), help="Input textbook chunks JSONL.")
    parser.add_argument("--out", default=str(DEFAULT_OUTPUT), help="Output canonical JSONL under runtime/.")
    parser.add_argument("--include-books", default="", help="Comma-separated book/title filters.")
    parser.add_argument("--limit", type=int, default=0, help="Optional chunk limit for smoke tests.")
    parser.add_argument("--validate-only", action="store_true", help="Validate an existing --out JSONL without exporting.")
    args = parser.parse_args()

    output_path = Path(args.out)
    if args.validate_only:
        result = validate_jsonl(output_path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    manifest_path = Path(args.manifest)
    chunks_path = Path(args.chunks)
    include_books = parse_include_books(args.include_books)
    records = build_canonical_records(manifest_path, chunks_path, output_path, include_books, args.limit)
    write_jsonl(output_path, records)
    result = validate_jsonl(output_path)
    print(json.dumps({"output": str(output_path), **result}, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
