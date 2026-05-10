#!/usr/bin/env python3
"""Build a PointPoint book/chapter/page section-summary tree artifact."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server.summary_tree import (  # noqa: E402
    SCHEMA_VERSION,
    build_summary_tree,
    parse_include_books,
    validate_summary_tree,
    write_summary_tree,
)


DEFAULT_INPUT = ROOT_DIR / "data" / "textbook_chunks.jsonl"
DEFAULT_OUTPUT = ROOT_DIR / "runtime" / "artifacts" / "default" / "section_summary_tree.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=str(DEFAULT_INPUT), help="Input textbook chunk JSONL or canonical JSONL.")
    parser.add_argument("--out", default=str(DEFAULT_OUTPUT), help="Ignored runtime JSON artifact path.")
    parser.add_argument(
        "--format",
        choices=["auto", "chunks", "canonical"],
        default="auto",
        help="Input format. auto detects canonical records by their kind field.",
    )
    parser.add_argument("--include-books", default="", help="Comma-separated book/title filters.")
    parser.add_argument("--limit", type=int, default=0, help="Optional loaded chunk limit for smoke tests.")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.out)
    include_books = parse_include_books(args.include_books)
    artifact = build_summary_tree(
        input_path,
        output_path=output_path,
        input_format=args.format,
        include_books=include_books,
        limit=args.limit,
    )
    errors = validate_summary_tree(artifact)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    write_summary_tree(output_path, artifact)
    stats = artifact["source_stats"]
    result = {
        "ok": True,
        "schema_version": SCHEMA_VERSION,
        "output": str(output_path),
        "input_format": artifact["source"]["input_format"],
        "book_count": stats["book_count"],
        "chapter_count": stats["chapter_count"],
        "page_count": stats["page_count"],
        "chunk_count": stats["chunk_count"],
        "char_count": stats["char_count"],
        "compression_signal": artifact["compression_signal"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
