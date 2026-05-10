#!/usr/bin/env python3
"""Evaluate PointPoint RAG retrieval quality against JSON fixtures."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT_DIR / "tests" / "fixtures" / "rag_queries.json"
DEFAULT_PAYLOAD = ROOT_DIR / "web" / "data" / "pointpoint_demo.json"
DEFAULT_INDEX = ROOT_DIR / "data" / "retrieval_index.sqlite"
DEFAULT_ALIASES = ROOT_DIR / "data" / "retrieval_aliases.json"


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str
    severity: str = "hard"

    def to_json(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "severity": self.severity,
            "detail": self.detail,
        }


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def add_root_to_path() -> None:
    root = str(ROOT_DIR)
    if root not in sys.path:
        sys.path.insert(0, root)


def normalize_book(value: Any) -> str:
    return str(value or "").strip()


def citation_book(citation: dict[str, Any]) -> str:
    return normalize_book(citation.get("book_title") or citation.get("bookTitle") or citation.get("book"))


def citation_page(citation: dict[str, Any]) -> int:
    try:
        return int(citation.get("page") or 0)
    except (TypeError, ValueError):
        return 0


def citation_text(citation: dict[str, Any]) -> str:
    parts = [
        citation_book(citation),
        str(citation.get("chapter") or ""),
        str(citation.get("excerpt") or ""),
        str(citation.get("answer") or ""),
    ]
    return " ".join(part for part in parts if part)


def top_citations(citations: list[dict[str, Any]], top_n: int) -> list[dict[str, Any]]:
    if top_n <= 0:
        return []
    return citations[:top_n]


def has_book(citation: dict[str, Any], expected_book: str) -> bool:
    return normalize_book(expected_book) in citation_book(citation)


def evaluate_allowed_books(citations: list[dict[str, Any]], allowed_books: list[str]) -> CheckResult:
    if not allowed_books:
        return CheckResult("allowed_books", True, "no allowed_books constraint")
    outside = [
        {"rank": rank, "book": citation_book(citation), "page": citation_page(citation)}
        for rank, citation in enumerate(citations, start=1)
        if not any(has_book(citation, book) for book in allowed_books)
    ]
    if outside:
        return CheckResult("allowed_books", False, f"citations outside selected books: {outside}")
    return CheckResult("allowed_books", True, f"all citations stayed within {allowed_books}")


def evaluate_required_books(citations: list[dict[str, Any]], required_books: list[str]) -> CheckResult:
    missing = []
    for book in required_books:
        if not any(has_book(citation, book) for citation in citations):
            missing.append(book)
    if missing:
        return CheckResult("required_books", False, f"missing required books: {missing}")
    return CheckResult("required_books", True, f"found required books: {required_books}")


def evaluate_required_phrases(
    citations: list[dict[str, Any]],
    required_phrases: list[dict[str, Any]],
) -> list[CheckResult]:
    results: list[CheckResult] = []
    for item in required_phrases:
        phrase = str(item.get("phrase") or "")
        within_top = int(item.get("within_top") or len(citations) or 1)
        window = top_citations(citations, within_top)
        found = [
            rank
            for rank, citation in enumerate(window, start=1)
            if phrase and phrase in citation_text(citation)
        ]
        results.append(
            CheckResult(
                f"required_phrase:{phrase}",
                bool(found),
                f"found ranks {found} within top {within_top}" if found else f"not found within top {within_top}",
            )
        )
    return results


def evaluate_page_hints(
    citations: list[dict[str, Any]],
    page_hints: list[dict[str, Any]],
) -> list[CheckResult]:
    results: list[CheckResult] = []
    for hint in page_hints:
        book = str(hint.get("book") or "")
        page = int(hint.get("page") or 0)
        tolerance = int(hint.get("tolerance") or 0)
        within_top = int(hint.get("within_top") or len(citations) or 1)
        matches = []
        for rank, citation in enumerate(top_citations(citations, within_top), start=1):
            if book and not has_book(citation, book):
                continue
            actual_page = citation_page(citation)
            if abs(actual_page - page) <= tolerance:
                matches.append({"rank": rank, "book": citation_book(citation), "page": actual_page})
        label = f"page_hint:{book}:p{page}"
        if matches:
            results.append(CheckResult(label, True, f"matched {matches} within top {within_top}"))
        else:
            results.append(
                CheckResult(
                    label,
                    False,
                    f"no citation for {book} p.{page} +/- {tolerance} within top {within_top}",
                )
            )
    return results


def evaluate_body_page_preference(
    citations: list[dict[str, Any]],
    preferences: list[dict[str, Any]],
) -> list[CheckResult]:
    results: list[CheckResult] = []
    for preference in preferences:
        book = str(preference.get("book") or "")
        min_page = int(preference.get("min_page") or 1)
        within_top = int(preference.get("within_top") or len(citations) or 1)
        min_count = int(preference.get("min_count") or 1)
        matches = [
            {"rank": rank, "book": citation_book(citation), "page": citation_page(citation)}
            for rank, citation in enumerate(top_citations(citations, within_top), start=1)
            if (not book or has_book(citation, book)) and citation_page(citation) >= min_page
        ]
        label = f"body_page_preference:{book or '*'}:min_page_{min_page}"
        if len(matches) >= min_count:
            results.append(CheckResult(label, True, f"matched {matches}"))
        else:
            results.append(
                CheckResult(
                    label,
                    False,
                    f"expected {min_count} citation(s) at page >= {min_page} within top {within_top}; got {matches}",
                )
            )
    return results


def evaluate_forbidden_front_matter(
    citations: list[dict[str, Any]],
    defaults: dict[str, Any],
    expect: dict[str, Any],
) -> CheckResult:
    phrases = list(defaults.get("forbidden_front_matter_phrases") or [])
    phrases.extend(expect.get("forbidden_front_matter_phrases") or [])
    phrases = [str(phrase) for phrase in dict.fromkeys(phrases) if str(phrase)]
    top_n = int(expect.get("forbidden_top_n") or defaults.get("forbidden_top_n") or len(citations) or 1)
    max_hits = int(expect.get("max_forbidden_front_matter_hits", 0))
    hits = []
    for rank, citation in enumerate(top_citations(citations, top_n), start=1):
        text = citation_text(citation)
        for phrase in phrases:
            if phrase in text:
                hits.append(
                    {
                        "rank": rank,
                        "book": citation_book(citation),
                        "page": citation_page(citation),
                        "phrase": phrase,
                    }
                )
    if len(hits) > max_hits:
        return CheckResult(
            "forbidden_front_matter_phrases",
            False,
            f"found {len(hits)} forbidden hit(s) in top {top_n}: {hits}",
        )
    return CheckResult(
        "forbidden_front_matter_phrases",
        True,
        f"found {len(hits)} forbidden hit(s) in top {top_n}, max allowed {max_hits}",
    )


def citation_summary(citation: dict[str, Any], rank: int) -> dict[str, Any]:
    excerpt = str(citation.get("excerpt") or "")
    return {
        "rank": rank,
        "book_title": citation_book(citation),
        "page": citation_page(citation),
        "score": citation.get("score"),
        "reason": citation.get("reason"),
        "source_type": citation.get("source_type"),
        "excerpt_preview": excerpt[:140],
    }


def evaluate_case(
    case: dict[str, Any],
    defaults: dict[str, Any],
    payload: dict[str, Any],
    index_path: Path | None,
    alias_path: Path | None,
) -> dict[str, Any]:
    from server.rag import answer_question

    question = str(case["question"])
    top_k = int(case.get("top_k") or defaults.get("top_k") or 5)
    response = answer_question(
        payload,
        question,
        top_k,
        str(index_path) if index_path and index_path.exists() else None,
        str(alias_path) if alias_path and alias_path.exists() else None,
    )
    citations = list(response.get("citations") or [])
    expect = dict(case.get("expect") or {})
    checks: list[CheckResult] = [
        CheckResult("citation_count", bool(citations), f"returned {len(citations)} citation(s)"),
        evaluate_allowed_books(citations, list(expect.get("allowed_books") or [])),
        evaluate_required_books(citations, list(expect.get("required_books") or [])),
        evaluate_forbidden_front_matter(citations, defaults, expect),
    ]
    checks.extend(evaluate_required_phrases(citations, list(expect.get("required_phrases") or [])))
    checks.extend(evaluate_page_hints(citations, list(expect.get("required_page_hints") or [])))
    checks.extend(evaluate_body_page_preference(citations, list(expect.get("body_page_preference") or [])))

    hard_failures = [check for check in checks if check.severity == "hard" and not check.passed]
    return {
        "id": case.get("id"),
        "question": question,
        "passed": not hard_failures,
        "hard_failure_count": len(hard_failures),
        "checks": [check.to_json() for check in checks],
        "citations": [citation_summary(citation, rank) for rank, citation in enumerate(citations, start=1)],
        "pipeline": response.get("pipeline") or {},
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE, help="RAG query fixture JSON path.")
    parser.add_argument("--payload", type=Path, default=DEFAULT_PAYLOAD, help="PointPoint payload JSON path.")
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX, help="SQLite retrieval index path.")
    parser.add_argument("--aliases", type=Path, default=DEFAULT_ALIASES, help="Retrieval aliases JSON path.")
    parser.add_argument("--output", type=Path, help="Optional JSON summary output path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    add_root_to_path()

    fixture = load_json(args.fixture)
    payload = load_json(args.payload)
    defaults = dict(fixture.get("defaults") or {})
    cases = list(fixture.get("cases") or [])
    if not cases:
        raise SystemExit(f"No RAG cases found in {args.fixture}")

    index_path = args.index if args.index.exists() else None
    alias_path = args.aliases if args.aliases.exists() else None

    case_results = [
        evaluate_case(case, defaults, payload, index_path, alias_path)
        for case in cases
    ]
    failed_cases = [item for item in case_results if not item["passed"]]
    summary = {
        "ok": not failed_cases,
        "fixture": str(args.fixture),
        "payload": str(args.payload),
        "index": str(index_path) if index_path else None,
        "aliases": str(alias_path) if alias_path else None,
        "case_count": len(case_results),
        "failed_case_count": len(failed_cases),
        "cases": case_results,
    }

    output = json.dumps(summary, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
