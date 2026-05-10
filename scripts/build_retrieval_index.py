#!/usr/bin/env python3
"""Build a deterministic SQLite FTS5 retrieval index for PointPoint chunks."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
DEFAULT_CHUNKS = ROOT_DIR / "data" / "textbook_chunks.jsonl"
DEFAULT_OUT = ROOT_DIR / "data" / "retrieval_index.sqlite"
DEFAULT_ALIAS_OUT = ROOT_DIR / "data" / "retrieval_aliases.json"
DEFAULT_EMBEDDING_BATCH_SIZE = int(os.getenv("POINTPOINT_EMBEDDING_BATCH_SIZE", "24") or "24")
DEFAULT_EMBEDDING_TEXT_CHARS = int(os.getenv("POINTPOINT_EMBEDDING_TEXT_CHARS", "1200") or "1200")
DEFAULT_EMBEDDING_DIMENSIONS = int(os.getenv("POINTPOINT_EMBEDDING_DIMENSIONS", "0") or "0")
DEFAULT_AUTO_EMBEDDINGS = os.getenv("POINTPOINT_EMBEDDING_ENABLED", "").strip().lower() in {"1", "true", "yes", "on"}

ASCII_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_+-]{1,}")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+")
LOW_VALUE_EVIDENCE_RE = re.compile(
    r"(ISBN|标准书号|出版发行|购书热线|定价|版权所有|责任编辑|责任校对|印刷|版次|印次|"
    r"主\s*编|副主编|编\s*者|人民卫生出版社|E\s*-\s*mail|前言|目录)"
)
DOT_LEADER_RE = re.compile(r"(\.{4,}|…{2,})")
EDITORIAL_FRONT_MATTER_RE = re.compile(
    r"(人体\s*解剖学名词|科学技术名词审定|计量单位|插图仍|套色线条图|规划教材|修订说明|课程思政)"
)

CJK_STOPWORDS = {
    "可以",
    "一个",
    "一种",
    "以及",
    "因此",
    "由于",
    "这些",
    "进行",
    "主要",
    "包括",
    "具有",
    "发生",
    "形成",
    "出现",
    "患者",
    "医学",
    "教材",
    "第版",
    "全国",
    "高等",
    "学校",
    "基础",
    "临床",
    "人民",
    "卫生",
    "出版社",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean_text(value: Any) -> str:
    text = str(value or "")
    text = CONTROL_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_book_title(book: str) -> str:
    title = clean_text(book)
    title = re.sub(r"^\d+[_\-\s]+", "", title)
    return title.strip() or title


def cjk_ngrams(text: str, min_n: int = 2, max_n: int = 4) -> list[str]:
    terms: list[str] = []
    for run in CJK_RUN_RE.findall(text):
        length = len(run)
        for size in range(min_n, max_n + 1):
            if length < size:
                continue
            terms.extend(run[index : index + size] for index in range(0, length - size + 1))
    return terms


def search_tokens(text: str) -> list[str]:
    normalized = clean_text(text).lower()
    tokens = [item.lower() for item in ASCII_TOKEN_RE.findall(normalized)]
    tokens.extend(cjk_ngrams(normalized, 2, 4))
    return [token for token in tokens if len(token) >= 2]


def top_keywords(text: str, limit: int = 18) -> list[str]:
    counts = Counter(cjk_ngrams(text, 2, 4))
    for token in list(counts):
        if token in CJK_STOPWORDS or token.isdigit():
            del counts[token]
    for token in ASCII_TOKEN_RE.findall(text):
        if len(token) >= 3:
            counts[token.lower()] += 2
    return [token for token, _ in counts.most_common(limit)]


def classify_chunk(text: str, *, page: int, chapter: str) -> dict[str, Any]:
    reasons: list[str] = []
    if LOW_VALUE_EVIDENCE_RE.search(text):
        reasons.append("publisher_or_front_matter_terms")
    if DOT_LEADER_RE.search(text):
        reasons.append("toc_dot_leaders")
    if page <= 18 and EDITORIAL_FRONT_MATTER_RE.search(text):
        reasons.append("editorial_front_matter")
    if page <= 5 and not chapter:
        reasons.append("early_page_without_chapter")
    noise_score = min(1.0, (0.28 * len(reasons)) + (0.22 if page <= 8 else 0.0))
    return {
        "content_type": "front_matter" if noise_score >= 0.5 else "body",
        "noise_score": round(noise_score, 3),
        "front_matter_reason": ",".join(reasons),
        "char_count": len(text),
        "token_count": len(search_tokens(text)),
    }


def chapter_hint(text: str) -> str:
    for pattern in (
        r"第[一二三四五六七八九十百\d]+[章节篇][^\s。；，]{0,24}",
        r"[一二三四五六七八九十]+、[^\s。；，]{2,24}",
    ):
        match = re.search(pattern, text)
        if match:
            return clean_text(match.group(0))[:80]
    return ""


def chunk_record(raw: dict[str, Any]) -> dict[str, Any]:
    text = clean_text(raw.get("text") or raw.get("excerpt") or "")
    book = normalize_book_title(raw.get("book") or raw.get("bookTitle") or raw.get("book_title") or "")
    chapter = clean_text(raw.get("chapter") or chapter_hint(text))
    page = int(raw.get("page") or 0)
    chunk_index = int(raw.get("chunk_index") or raw.get("chunkIndex") or 0)
    keywords = top_keywords(text)
    aliases = list(dict.fromkeys([book, book.replace(" ", ""), chapter, *keywords]))
    aliases = [alias for alias in aliases if alias and len(alias) >= 2]
    excerpt = text[:360]
    quality = classify_chunk(text, page=page, chapter=chapter)
    return {
        "id": str(raw.get("id") or f"{book}-{page}-{chunk_index}"),
        "book": book,
        "chapter": chapter,
        "page": page,
        "chunk_index": chunk_index,
        "text": text,
        "excerpt": excerpt,
        "keywords": keywords,
        "aliases": aliases[:32],
        **quality,
    }


def read_chunks(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = chunk_record(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Bad JSONL at {path}:{line_number}: {exc}") from exc
            if record["text"]:
                records.append(record)
    return records


def parse_include_books(value: str | None) -> set[str]:
    if not value:
        return set()
    return {
        normalize_book_title(item)
        for item in re.split(r"[,，;；\n]+", value)
        if normalize_book_title(item)
    }


def filter_records_by_books(records: list[dict[str, Any]], include_books: set[str]) -> list[dict[str, Any]]:
    if not include_books:
        return records
    return [record for record in records if normalize_book_title(record["book"]) in include_books]


def connect_index(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS meta;
        DROP TABLE IF EXISTS chunks;
        DROP TABLE IF EXISTS alias_map;
        DROP TABLE IF EXISTS chunk_embeddings;
        DROP TABLE IF EXISTS chunk_fts;

        CREATE TABLE meta(
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );

        CREATE TABLE chunks(
          rowid INTEGER PRIMARY KEY,
          id TEXT UNIQUE NOT NULL,
          book TEXT NOT NULL,
          chapter TEXT NOT NULL,
          page INTEGER NOT NULL,
          chunk_index INTEGER NOT NULL,
          excerpt TEXT NOT NULL,
          text TEXT NOT NULL,
          keywords_json TEXT NOT NULL,
          aliases_json TEXT NOT NULL,
          content_type TEXT NOT NULL DEFAULT 'body',
          noise_score REAL NOT NULL DEFAULT 0,
          front_matter_reason TEXT NOT NULL DEFAULT '',
          char_count INTEGER NOT NULL DEFAULT 0,
          token_count INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE alias_map(
          alias TEXT NOT NULL,
          chunk_id TEXT NOT NULL,
          book TEXT NOT NULL,
          page INTEGER NOT NULL,
          weight REAL NOT NULL,
          PRIMARY KEY(alias, chunk_id)
        );

        CREATE TABLE chunk_embeddings(
          chunk_id TEXT PRIMARY KEY,
          model TEXT NOT NULL,
          dims INTEGER NOT NULL,
          embedding_json TEXT NOT NULL,
          created_at TEXT NOT NULL
        );

        CREATE VIRTUAL TABLE chunk_fts USING fts5(
          chunk_id UNINDEXED,
          book,
          chapter,
          text,
          aliases,
          tokenize='unicode61'
        );

        CREATE INDEX idx_chunks_book_page ON chunks(book, page);
        CREATE INDEX idx_alias_map_alias ON alias_map(alias);
        CREATE INDEX idx_chunk_embeddings_model_dims ON chunk_embeddings(model, dims);
        """
    )


def index_records(conn: sqlite3.Connection, records: list[dict[str, Any]], source_path: Path) -> dict[str, Any]:
    create_schema(conn)
    alias_refs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    with conn:
        conn.executemany(
            "INSERT INTO meta(key, value) VALUES (?, ?)",
            [
                ("schema_version", "2"),
                ("chunk_contract_schema", "pointpoint.rag.chunk.v2"),
                ("chunk_contract_unit", "source_chunk_or_atomic_knowledge_point"),
                ("chunk_contract_target_chars", "500-800"),
                ("chunk_contract_target_overlap_chars", "50-100"),
                ("created_at", utc_now()),
                ("source_path", str(source_path)),
                ("chunk_count", str(len(records))),
            ],
        )
        for record in records:
            cursor = conn.execute(
                """
                INSERT INTO chunks(
                  id, book, chapter, page, chunk_index, excerpt, text, keywords_json, aliases_json,
                  content_type, noise_score, front_matter_reason, char_count, token_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["id"],
                    record["book"],
                    record["chapter"],
                    record["page"],
                    record["chunk_index"],
                    record["excerpt"],
                    record["text"],
                    json.dumps(record["keywords"], ensure_ascii=False),
                    json.dumps(record["aliases"], ensure_ascii=False),
                    record["content_type"],
                    record["noise_score"],
                    record["front_matter_reason"],
                    record["char_count"],
                    record["token_count"],
                ),
            )
            rowid = cursor.lastrowid
            weighted_aliases = {alias: 2.0 for alias in record["aliases"]}
            for keyword in record["keywords"]:
                weighted_aliases.setdefault(keyword, 1.2)
            for alias, weight in weighted_aliases.items():
                if len(alias_refs[alias]) < 120:
                    alias_refs[alias].append(
                        {"chunk_id": record["id"], "book": record["book"], "page": record["page"], "weight": weight}
                    )
                conn.execute(
                    "INSERT OR IGNORE INTO alias_map(alias, chunk_id, book, page, weight) VALUES (?, ?, ?, ?, ?)",
                    (alias, record["id"], record["book"], record["page"], weight),
                )
            text_tokens = " ".join(search_tokens(record["text"]))
            aliases_for_fts = [alias for alias in record["aliases"] if alias != record["book"]]
            alias_tokens = " ".join(search_tokens(" ".join(aliases_for_fts)))
            conn.execute(
                "INSERT INTO chunk_fts(rowid, chunk_id, book, chapter, text, aliases) VALUES (?, ?, ?, ?, ?, ?)",
                (rowid, record["id"], record["book"], record["chapter"], text_tokens, alias_tokens),
            )
    return {
        "version": 1,
        "created_at": utc_now(),
        "source_path": str(source_path),
        "chunk_count": len(records),
        "aliases": alias_refs,
    }


def normalize_embedding(values: Any) -> list[float] | None:
    if not isinstance(values, list) or not values:
        return None
    vector: list[float] = []
    try:
        vector = [float(value) for value in values]
    except (TypeError, ValueError):
        return None
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return None
    return [round(value / norm, 6) for value in vector]


def embedding_text(record: dict[str, Any], limit: int) -> str:
    text = " ".join(
        [
            f"教材：{record['book']}",
            f"章节：{record['chapter']}",
            f"关键词：{' '.join(record['keywords'][:8])}",
            f"正文：{record['text']}",
        ]
    )
    return clean_text(text)[: max(120, limit)]


def build_embedding_cache(
    conn: sqlite3.Connection,
    records: list[dict[str, Any]],
    *,
    batch_size: int = DEFAULT_EMBEDDING_BATCH_SIZE,
    text_chars: int = DEFAULT_EMBEDDING_TEXT_CHARS,
    dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
) -> dict[str, Any]:
    """Optionally enrich the retrieval index with cached dense embeddings."""

    from server.model_clients import OpenAICompatibleClient

    client = OpenAICompatibleClient.from_env()
    model_status = client.capability_status("embedding")
    if model_status["status"] != "configured":
        return {
            "status": "not_configured",
            "model_status": model_status,
            "stored": 0,
            "fallback": "sqlite_fts5_bm25_alias_rrf",
        }

    batch_size = max(1, batch_size)
    text_chars = max(120, text_chars)
    stored = 0
    dims = 0
    started_at = utc_now()
    for offset in range(0, len(records), batch_size):
        batch = records[offset : offset + batch_size]
        texts = [embedding_text(record, text_chars) for record in batch]
        result = client.embed_texts(texts, dimensions=dimensions if dimensions > 0 else None)
        if result["status"] != "succeeded":
            return {
                "status": result["status"],
                "model": model_status["model"],
                "stored": stored,
                "error": result.get("error") or result.get("raw_text"),
                "fallback": "sqlite_fts5_bm25_alias_rrf",
            }
        embeddings = result.get("embeddings") or []
        if len(embeddings) != len(batch):
            return {
                "status": "invalid_response",
                "model": model_status["model"],
                "stored": stored,
                "error": f"embedding count mismatch: expected {len(batch)}, got {len(embeddings)}",
                "fallback": "sqlite_fts5_bm25_alias_rrf",
            }
        rows = []
        for record, raw_embedding in zip(batch, embeddings):
            vector = normalize_embedding(raw_embedding)
            if not vector:
                continue
            dims = len(vector)
            rows.append(
                (
                    record["id"],
                    model_status["model"],
                    dims,
                    json.dumps(vector, separators=(",", ":")),
                    started_at,
                )
            )
        if rows:
            with conn:
                conn.executemany(
                    """
                    INSERT OR REPLACE INTO chunk_embeddings(chunk_id, model, dims, embedding_json, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    rows,
                )
            stored += len(rows)

    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
            [
                ("embedding_status", "succeeded"),
                ("embedding_model", model_status["model"]),
                ("embedding_dims", str(dims)),
                ("embedding_count", str(stored)),
                ("embedding_text_chars", str(text_chars)),
                ("embedding_created_at", started_at),
            ],
        )
    return {
        "status": "succeeded",
        "provider": model_status.get("provider"),
        "model": model_status["model"],
        "dims": dims,
        "stored": stored,
        "text_chars": text_chars,
        "batch_size": batch_size,
    }


def write_alias_index(path: Path, alias_index: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serializable = {
        **alias_index,
        "aliases": {alias: refs for alias, refs in sorted(alias_index["aliases"].items())},
    }
    path.write_text(json.dumps(serializable, ensure_ascii=False, indent=2), encoding="utf-8")


def build_retrieval_index(
    chunks_path: Path,
    out_path: Path,
    alias_out_path: Path,
    *,
    with_embeddings: bool = False,
    embedding_batch_size: int = DEFAULT_EMBEDDING_BATCH_SIZE,
    embedding_text_chars: int = DEFAULT_EMBEDDING_TEXT_CHARS,
    embedding_dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS,
    include_books: set[str] | None = None,
) -> dict[str, Any]:
    """Build a private deterministic retrieval index from textbook chunk JSONL."""

    requested_books = include_books or set()
    records = filter_records_by_books(read_chunks(chunks_path), requested_books)
    if not records:
        suffix = f" for books {sorted(requested_books)}" if requested_books else ""
        raise ValueError(f"No chunks found in {chunks_path}{suffix}")
    conn = connect_index(out_path)
    try:
        alias_index = index_records(conn, records, chunks_path)
        write_alias_index(alias_out_path, alias_index)
        embedding_result = (
            build_embedding_cache(
                conn,
                records,
                batch_size=embedding_batch_size,
                text_chars=embedding_text_chars,
                dimensions=embedding_dimensions,
            )
            if with_embeddings
            else {"status": "disabled", "stored": 0, "fallback": "sqlite_fts5_bm25_alias_rrf"}
        )
        return {
            "chunks": len(records),
            "index_path": str(out_path),
            "alias_path": str(alias_out_path),
            "aliases": len(alias_index.get("aliases", {})),
            "include_books": sorted(requested_books),
            "embedding": embedding_result,
        }
    finally:
        conn.close()


def smoke_query(conn: sqlite3.Connection, query: str) -> list[tuple[str, str, int, str, float, float]]:
    terms = search_tokens(query)[:16]
    if not terms:
        return []
    match = " OR ".join(f'"{term.replace(chr(34), chr(34) + chr(34))}"' for term in terms)
    rows = conn.execute(
        """
        SELECT c.id, c.book, c.page, c.content_type, c.noise_score, bm25(chunk_fts, 1.3, 1.0, 2.0, 2.4) AS bm25_score
        FROM chunk_fts
        JOIN chunks c ON c.rowid = chunk_fts.rowid
        WHERE chunk_fts MATCH ?
        ORDER BY bm25_score ASC
        LIMIT 5
        """,
        (match,),
    ).fetchall()
    return [(row[0], row[1], int(row[2]), row[3], float(row[4]), float(row[5])) for row in rows]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS, help="Input textbook chunk JSONL path.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output SQLite FTS5 index path.")
    parser.add_argument("--alias-out", type=Path, default=DEFAULT_ALIAS_OUT, help="Output alias JSON path.")
    parser.add_argument(
        "--with-embeddings",
        action="store_true",
        default=DEFAULT_AUTO_EMBEDDINGS,
        help="Call the configured embedding model and cache vectors. Also defaults on when POINTPOINT_EMBEDDING_ENABLED=1.",
    )
    parser.add_argument("--no-embeddings", dest="with_embeddings", action="store_false", help="Disable embedding calls for this build.")
    parser.add_argument("--embedding-batch-size", type=int, default=DEFAULT_EMBEDDING_BATCH_SIZE)
    parser.add_argument("--embedding-text-chars", type=int, default=DEFAULT_EMBEDDING_TEXT_CHARS)
    parser.add_argument("--embedding-dimensions", type=int, default=DEFAULT_EMBEDDING_DIMENSIONS)
    parser.add_argument("--include-books", default="", help="Comma-separated normalized book titles to index.")
    parser.add_argument("--smoke-query", default="", help="Optional query to verify the built index.")
    args = parser.parse_args()

    result = build_retrieval_index(
        args.chunks,
        args.out,
        args.alias_out,
        with_embeddings=args.with_embeddings,
        embedding_batch_size=args.embedding_batch_size,
        embedding_text_chars=args.embedding_text_chars,
        embedding_dimensions=args.embedding_dimensions,
        include_books=parse_include_books(args.include_books),
    )
    conn = sqlite3.connect(args.out)
    try:
        print(f"indexed chunks={result['chunks']} sqlite={args.out} aliases={args.alias_out}")
        embedding = result["embedding"]
        embedding_line = f"embedding status={embedding.get('status')} stored={embedding.get('stored', 0)}"
        if embedding.get("model"):
            embedding_line += f" model={embedding.get('model')}"
        if embedding.get("dims"):
            embedding_line += f" dims={embedding.get('dims')}"
        if embedding.get("error"):
            embedding_line += f" error={str(embedding.get('error'))[:240]}"
        print(embedding_line)
        if args.smoke_query:
            hits = smoke_query(conn, args.smoke_query)
            if not hits:
                raise SystemExit(f"Smoke query returned no hits: {args.smoke_query}")
            for rank, (chunk_id, book, page, content_type, noise_score, score) in enumerate(hits, start=1):
                print(
                    f"{rank}. bm25={score:.4f} {book} p.{page} "
                    f"type={content_type} noise={noise_score:.2f} chunk={chunk_id}"
                )
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
