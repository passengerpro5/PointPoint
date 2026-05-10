#!/usr/bin/env python3
"""Small dependency-free keyword search over extracted textbook chunks."""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path


TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2}|[A-Za-z0-9_+-]{2,}")


def tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]


def score(query_terms: list[str], text: str) -> float:
    counts = Counter(tokens(text))
    if not counts:
        return 0.0
    total = sum(counts.values())
    value = 0.0
    for term in query_terms:
        tf = counts.get(term, 0)
        if tf:
            value += (1 + math.log(tf)) / math.sqrt(total)
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--chunks", default="data/textbook_chunks.jsonl")
    parser.add_argument("--top-k", type=int, default=8)
    args = parser.parse_args()

    q_terms = tokens(args.query)
    if not q_terms:
        raise SystemExit("Query has no searchable tokens.")

    hits = []
    with Path(args.chunks).open("r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            s = score(q_terms, record["text"])
            if s > 0:
                hits.append((s, record))

    hits.sort(key=lambda item: item[0], reverse=True)
    for rank, (s, r) in enumerate(hits[: args.top_k], start=1):
        text = r["text"].replace("\n", " ")
        if len(text) > 220:
            text = text[:220] + "..."
        print(f"{rank}. score={s:.4f} {r['book']} p.{r['page']} chunk={r['chunk_index']}")
        print(text)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
