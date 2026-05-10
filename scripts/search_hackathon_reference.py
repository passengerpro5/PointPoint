#!/usr/bin/env python3
"""Search the local hackathon reference knowledge base."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "knowledge" / "hackathon-reference" / "source-registry.jsonl"
DOC_DIR = ROOT / "docs" / "knowledge" / "hackathon-reference"


def load_registry() -> list[dict]:
    rows: list[dict] = []
    with REGISTRY.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Invalid JSONL at {REGISTRY}:{line_no}: {exc}") from exc
    return rows


def text_blob(row: dict) -> str:
    parts = [
        row.get("id", ""),
        row.get("category", ""),
        row.get("name", ""),
        row.get("time", ""),
        row.get("source_type", ""),
        row.get("url", ""),
        row.get("adoption", ""),
        row.get("reliability", ""),
        row.get("note", ""),
        " ".join(row.get("tags", [])),
    ]
    return "\n".join(parts).lower()


def score_row(row: dict, terms: list[str]) -> int:
    blob = text_blob(row)
    score = 0
    matched = False
    for term in terms:
        term_l = term.lower()
        if term_l in blob:
            matched = True
            score += 3 if term_l in row.get("name", "").lower() else 1
    if not matched:
        return 0
    if row.get("adoption") == "core":
        score += 1
    if row.get("reliability") == "high":
        score += 1
    return score


def matches_filters(row: dict, category: str | None, tag: str | None) -> bool:
    if category and row.get("category") != category:
        return False
    if tag and tag not in row.get("tags", []):
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*", help="Search terms. Use Chinese or English.")
    parser.add_argument("--category", help="Filter by category, e.g. winning_case, product, evaluation.")
    parser.add_argument("--tag", help="Filter by tag, e.g. core, claim-audit, medical-education.")
    parser.add_argument("--limit", type=int, default=12, help="Maximum rows to print.")
    parser.add_argument("--show-url", action="store_true", help="Print URLs.")
    parser.add_argument("--list-categories", action="store_true", help="List known categories and exit.")
    parser.add_argument("--list-tags", action="store_true", help="List known tags and exit.")
    args = parser.parse_args()

    rows = load_registry()

    if args.list_categories:
        for category in sorted({row.get("category", "") for row in rows}):
            print(category)
        return 0

    if args.list_tags:
        tags = set()
        for row in rows:
            tags.update(row.get("tags", []))
        for tag in sorted(tags):
            print(tag)
        return 0

    filtered = [row for row in rows if matches_filters(row, args.category, args.tag)]
    terms = args.terms

    if terms:
        ranked = [(score_row(row, terms), row) for row in filtered]
        ranked = [(score, row) for score, row in ranked if score > 0]
        ranked.sort(key=lambda item: (-item[0], item[1].get("category", ""), item[1].get("name", "")))
        results = [row for _, row in ranked[: args.limit]]
    else:
        results = filtered[: args.limit]

    for row in results:
        tags = ",".join(row.get("tags", []))
        print(f"[{row.get('category')}] {row.get('name')} ({row.get('adoption')}/{row.get('reliability')})")
        print(f"  tags: {tags}")
        print(f"  note: {row.get('note')}")
        if args.show_url:
            print(f"  url: {row.get('url')}")
    if not results:
        print("No matching entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
