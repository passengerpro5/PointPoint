"""Deterministic retrieval helpers for PointPoint citation evidence."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
from typing import Any


CHUNK_CONTRACT = {
    "schema_version": "pointpoint.rag.chunk.v2",
    "unit": "source_chunk_or_atomic_knowledge_point",
    "target_chars": "500-800",
    "target_overlap_chars": "50-100",
    "citation_fields": ["book_title", "chapter", "page", "chunk_id", "excerpt"],
    "privacy": "short_excerpt_only_no_pdf_or_full_text",
}
LOCAL_VECTOR_MODEL = "pointpoint-local-hashed-ngram-v1"
LOCAL_VECTOR_DIMS = 128
ASCII_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_+-]{1,}")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+")
LOW_VALUE_EVIDENCE_RE = re.compile(
    r"(ISBN|标准书号|出版发行|购书热线|定价|版权所有|责任编辑|责任校对|印刷|版次|印次|"
    r"主\s*编|副主编|编\s*者|人民卫生出版社|E\s*-\s*mail|前言|目录)"
)
LOW_VALUE_QUERY_RE = re.compile(r"(ISBN|书号|出版社|出版|定价|主编|版次|印次|前言|目录)")
DOT_LEADER_RE = re.compile(r"(\.{4,}|…{2,})")
EDITORIAL_FRONT_MATTER_RE = re.compile(
    r"(人体\s*解剖学名词|科学技术名词审定|计量单位|插图仍|套色线条图|规划教材|修订说明|课程思政)"
)


def clean_text(value: Any) -> str:
    text = str(value or "")
    text = CONTROL_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def cjk_ngrams(text: str, min_n: int = 2, max_n: int = 4) -> list[str]:
    terms: list[str] = []
    for run in CJK_RUN_RE.findall(text):
        length = len(run)
        for size in range(min_n, max_n + 1):
            if length >= size:
                terms.extend(run[index : index + size] for index in range(0, length - size + 1))
    return terms


def query_terms(text: str, limit: int = 36) -> list[str]:
    normalized = clean_text(text).lower()
    terms = [item.lower() for item in ASCII_TOKEN_RE.findall(normalized)]
    terms.extend(cjk_ngrams(normalized, 2, 4))
    seen: set[str] = set()
    output: list[str] = []
    for term in terms:
        if len(term) < 2 or term in seen:
            continue
        seen.add(term)
        output.append(term)
        if len(output) >= limit:
            break
    return output


def local_semantic_vector(text: str, dims: int = LOCAL_VECTOR_DIMS) -> list[float]:
    """Build a deterministic token-hash vector for offline semantic recall."""

    vector = [0.0] * dims
    for term, count in Counter(query_terms(text, limit=240)).items():
        digest = sha1(term.encode("utf-8", "ignore")).digest()
        index = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign * (1.0 + math.log1p(count))
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def normalize_book_title(book: str) -> str:
    title = clean_text(book)
    return re.sub(r"^\d+[_\-\s]+", "", title).strip() or title


def payload_allowed_books(payload: dict[str, Any]) -> set[str]:
    books: set[str] = set()
    for book in payload.get("books", []):
        title = book.get("title") or book.get("bookTitle") or book.get("name") or book.get("id")
        if title:
            books.add(normalize_book_title(title))
    for title in payload.get("inputScope", {}).get("selectedBooks", []):
        if title:
            books.add(normalize_book_title(str(title)))
    return books


def query_selected_books(question: str, allowed_books: set[str]) -> set[str]:
    normalized = clean_text(question)
    selected = {book for book in allowed_books if book and book in normalized}
    return selected or allowed_books


def strip_book_titles_from_question(question: str, allowed_books: set[str]) -> str:
    """Use textbook names as filters, not evidence terms, when useful terms remain."""

    stripped = clean_text(question)
    for book in sorted(allowed_books, key=len, reverse=True):
        stripped = stripped.replace(book, " ")
    stripped = clean_text(stripped)
    return stripped or clean_text(question)


def expand_domain_query(question: str) -> str:
    """Add conservative medical-education query hints for sparse textbook wording."""

    additions: list[str] = []
    if re.search(r"(解剖定位|定位|位置|体表|毗邻|局部解剖)", question):
        additions.extend(["位置", "体表标志", "投影", "层次", "毗邻"])
    if re.search(r"(炎症|局部组织反应|基本病理变化)", question):
        additions.extend(["局部组织", "变质", "渗出", "增生"])
    if re.search(r"(坏死|细胞死亡)", question):
        additions.extend(["坏死", "细胞", "细胞核", "凝固性坏死", "液化性坏死"])
    if not additions:
        return clean_text(question)
    seen = set(query_terms(question, limit=160))
    extra = [term for term in additions if term not in seen]
    return clean_text(" ".join([question, *extra]))


def is_book_title_alias(alias: str, allowed_books: set[str]) -> bool:
    normalized = normalize_book_title(alias)
    return bool(normalized and normalized in allowed_books)


def is_low_value_evidence(item: dict[str, Any], question: str) -> bool:
    if LOW_VALUE_QUERY_RE.search(question):
        return False
    text = clean_text(" ".join([item.get("chapter", ""), item.get("excerpt", ""), item.get("text", "")]))
    if not text:
        return True
    signal_count = len(LOW_VALUE_EVIDENCE_RE.findall(text))
    page = int(item.get("page") or 0)
    chapter = clean_text(item.get("chapter", ""))
    if signal_count >= 2 and page <= 12:
        return True
    if signal_count >= 1 and page <= 5 and not chapter:
        return True
    if page <= 25 and len(DOT_LEADER_RE.findall(text)) >= 2:
        return True
    if page <= 18 and EDITORIAL_FRONT_MATTER_RE.search(text):
        return True
    return False


def estimate_noise(text: str, page: int, chapter: str) -> tuple[str, float, str]:
    """Classify chunk quality without storing private text externally."""

    normalized = clean_text(text)
    reasons: list[str] = []
    if LOW_VALUE_EVIDENCE_RE.search(normalized):
        reasons.append("publisher_or_front_matter_terms")
    if DOT_LEADER_RE.search(normalized):
        reasons.append("toc_dot_leaders")
    if page <= 18 and EDITORIAL_FRONT_MATTER_RE.search(normalized):
        reasons.append("editorial_front_matter")
    if page <= 5 and not clean_text(chapter):
        reasons.append("early_page_without_chapter")
    score = min(1.0, (0.28 * len(reasons)) + (0.22 if page <= 8 else 0.0))
    content_type = "front_matter" if score >= 0.5 else "body"
    return content_type, round(score, 3), ",".join(reasons)


def payload_documents(payload: dict[str, Any], max_atomic: int = 2000) -> list[dict[str, Any]]:
    """Load compact payload evidence for fallback retrieval."""

    docs: list[dict[str, Any]] = []
    for chunk in payload.get("chunks", []):
        excerpt = clean_text(chunk.get("excerpt") or chunk.get("text") or "")
        book = normalize_book_title(chunk.get("bookTitle") or chunk.get("book") or chunk.get("book_title") or "")
        chapter = clean_text(chunk.get("chapter") or "")
        page = int(chunk.get("page") or 0)
        text = " ".join(
            [
                book,
                chapter,
                excerpt,
                " ".join(clean_text(item) for item in chunk.get("keywords", [])),
            ]
        ).strip()
        if not text:
            continue
        content_type, noise_score, front_matter_reason = estimate_noise(text, page, chapter)
        docs.append(
            {
                "id": str(chunk.get("id") or f"chunk-{len(docs) + 1}"),
                "chunk_id": str(chunk.get("id") or f"chunk-{len(docs) + 1}"),
                "source_chunk_id": str(chunk.get("id") or f"chunk-{len(docs) + 1}"),
                "source_type": "chunk",
                "book_title": book,
                "chapter": chapter,
                "page": page,
                "excerpt": excerpt,
                "keywords": [clean_text(item) for item in chunk.get("keywords", []) if clean_text(item)],
                "aliases": [],
                "text": text,
                "content_type": content_type,
                "noise_score": noise_score,
                "front_matter_reason": front_matter_reason,
                "char_count": len(excerpt),
                "token_count": len(query_terms(text, limit=10000)),
            }
        )

    for point in payload.get("atomic", {}).get("knowledgePoints", [])[:max_atomic]:
        excerpt = clean_text(point.get("text") or point.get("excerpt") or "")
        book = normalize_book_title(point.get("bookTitle") or point.get("book") or point.get("book_title") or "")
        text = " ".join([book, clean_text(point.get("chapter") or ""), excerpt]).strip()
        if not text:
            continue
        docs.append(
            {
                "id": str(point.get("id") or f"kp-{len(docs) + 1}"),
                "chunk_id": str(point.get("id") or f"kp-{len(docs) + 1}"),
                "source_chunk_id": str(point.get("sourceChunkId") or point.get("chunk_id") or point.get("id") or ""),
                "source_type": "atomic_knowledge_point",
                "book_title": book,
                "chapter": clean_text(point.get("chapter") or ""),
                "page": int(point.get("page") or 0),
                "excerpt": excerpt,
                "keywords": [],
                "aliases": [],
                "text": text,
                "content_type": "atomic_knowledge_point",
                "noise_score": 0.0,
                "front_matter_reason": "",
                "char_count": len(excerpt),
                "token_count": len(query_terms(text, limit=10000)),
            }
        )
    return docs


def lexical_score(terms: list[str], document: dict[str, Any]) -> float:
    counts = Counter(query_terms(document.get("text", ""), limit=240))
    if not counts:
        return 0.0
    score = 0.0
    aliases = [item.lower() for item in document.get("aliases", []) + document.get("keywords", []) if item]
    for term in terms:
        tf = counts.get(term, 0)
        if tf:
            score += 1.0 + math.log1p(tf)
        for alias in aliases:
            if term == alias or (len(term) >= 2 and term in alias):
                score += 1.25
    return score


def fallback_retrieve(payload: dict[str, Any], question: str, top_k: int) -> list[dict[str, Any]]:
    terms = query_terms(question)
    hits: list[dict[str, Any]] = []
    for document in payload_documents(payload):
        score = lexical_score(terms, document)
        if score <= 0:
            continue
        item = dict(document)
        item["score"] = round(score, 6)
        item["reason"] = "payload_lexical"
        item["source_rank"] = len(hits) + 1
        hits.append(item)
    hits.sort(key=lambda item: (-item["score"], item["book_title"], item["page"], item["chunk_id"]))
    return hits[: max(top_k, 1)]


def quote_fts_token(token: str) -> str:
    return '"' + token.replace('"', '""') + '"'


def fts_match_query(terms: list[str]) -> str:
    return " OR ".join(quote_fts_token(term) for term in terms[:36])


def sqlite_row_to_item(row: sqlite3.Row, reason: str) -> dict[str, Any]:
    keywords = json.loads(row["keywords_json"] or "[]")
    aliases = json.loads(row["aliases_json"] or "[]")
    text = row["text"]
    page = int(row["page"] or 0)
    chapter = row["chapter"]
    content_type, noise_score, front_matter_reason = estimate_noise(text, page, chapter)
    return {
        "id": row["id"],
        "chunk_id": row["id"],
        "source_chunk_id": row["id"],
        "source_type": "chunk",
        "book_title": row["book"],
        "chapter": chapter,
        "page": page,
        "excerpt": row["excerpt"],
        "keywords": keywords,
        "aliases": aliases,
        "text": text,
        "score": float(row["score"]),
        "reason": reason,
        "content_type": row["content_type"] if "content_type" in row.keys() else content_type,
        "noise_score": float(row["noise_score"]) if "noise_score" in row.keys() else noise_score,
        "front_matter_reason": row["front_matter_reason"] if "front_matter_reason" in row.keys() else front_matter_reason,
        "char_count": int(row["char_count"]) if "char_count" in row.keys() else len(text),
        "token_count": int(row["token_count"]) if "token_count" in row.keys() else len(query_terms(text, limit=10000)),
    }


def within_allowed_books(item: dict[str, Any], allowed_books: set[str]) -> bool:
    if not allowed_books:
        return True
    return normalize_book_title(item.get("book_title", "")) in allowed_books


def sqlite_retrieve(index_path: Path, question: str, top_k: int, allowed_books: set[str]) -> list[dict[str, Any]]:
    if not index_path.exists():
        return []
    terms = query_terms(question)
    if not terms:
        return []
    match = fts_match_query(terms)
    conn = sqlite3.connect(index_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT
              c.id,
              c.book,
              c.chapter,
              c.page,
              c.excerpt,
              c.text,
              c.keywords_json,
              c.aliases_json,
              -bm25(chunk_fts, 1.3, 1.0, 2.0, 2.4) AS score
            FROM chunk_fts
            JOIN chunks c ON c.rowid = chunk_fts.rowid
            WHERE chunk_fts MATCH ?
            ORDER BY bm25(chunk_fts, 1.3, 1.0, 2.0, 2.4) ASC
            LIMIT ?
            """,
            (match, max(top_k * 16, 80)),
        ).fetchall()
        hits = [
            item
            for row in rows
            if within_allowed_books((item := sqlite_row_to_item(row, "sqlite_fts_bm25")), allowed_books)
        ]
        for rank, item in enumerate(hits, start=1):
            item["source_rank"] = rank
        return hits
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def normalize_embedding(values: Any) -> list[float] | None:
    if not isinstance(values, list) or not values:
        return None
    try:
        vector = [float(value) for value in values]
    except (TypeError, ValueError):
        return None
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return None
    return [value / norm for value in vector]


def dot_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return 0.0
    return sum(a * b for a, b in zip(left, right))


def sqlite_all_documents(index_path: Path | None, allowed_books: set[str], limit: int = 50000) -> list[dict[str, Any]]:
    if not index_path or not index_path.exists():
        return []
    conn = sqlite3.connect(index_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT
              id,
              book,
              chapter,
              page,
              excerpt,
              text,
              keywords_json,
              aliases_json,
              0.0 AS score
            FROM chunks
            ORDER BY book, page, chunk_index, id
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            item
            for row in rows
            if within_allowed_books((item := sqlite_row_to_item(row, "local_semantic_vector")), allowed_books)
        ]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def local_semantic_retrieve(
    index_path: Path | None,
    payload: dict[str, Any],
    question: str,
    top_k: int,
    allowed_books: set[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Offline semantic retrieval using deterministic hashed n-gram vectors."""

    documents = sqlite_all_documents(index_path, allowed_books) or [
        item for item in payload_documents(payload) if within_allowed_books(item, allowed_books)
    ]
    query_vector = local_semantic_vector(question)
    hits: list[dict[str, Any]] = []
    for document in documents:
        text = " ".join(
            [
                document.get("book_title", ""),
                document.get("chapter", ""),
                " ".join(document.get("keywords", [])[:10]),
                document.get("excerpt", ""),
                document.get("text", ""),
            ]
        )
        score = dot_similarity(query_vector, local_semantic_vector(text))
        if score <= 0:
            continue
        item = dict(document)
        item["score"] = round(score, 6)
        item["reason"] = "local_semantic_vector"
        hits.append(item)
    hits.sort(key=lambda item: (-item["score"], item["book_title"], item["page"], item["chunk_id"]))
    limit = max(top_k * 16, 80)
    hits = hits[:limit]
    for rank, item in enumerate(hits, start=1):
        item["source_rank"] = rank
    return hits, {
        "status": "succeeded",
        "provider": "local",
        "model": LOCAL_VECTOR_MODEL,
        "dims": LOCAL_VECTOR_DIMS,
        "documents": len(documents),
        "returned": len(hits),
    }


def embedding_inventory(conn: sqlite3.Connection) -> dict[str, Any]:
    try:
        row = conn.execute(
            """
            SELECT model, dims, COUNT(*) AS count
            FROM chunk_embeddings
            GROUP BY model, dims
            ORDER BY count DESC
            LIMIT 1
            """
        ).fetchone()
    except sqlite3.Error:
        return {"status": "not_indexed", "count": 0}
    if not row:
        return {"status": "not_indexed", "count": 0}
    return {
        "status": "indexed",
        "model": row["model"],
        "dims": int(row["dims"] or 0),
        "count": int(row["count"] or 0),
    }


def dense_embedding_retrieve(
    index_path: Path | None,
    question: str,
    top_k: int,
    allowed_books: set[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Retrieve semantic candidates from cached dense vectors when configured."""

    if not index_path or not index_path.exists():
        return [], {"status": "missing_index", "count": 0}

    conn = sqlite3.connect(index_path)
    conn.row_factory = sqlite3.Row
    try:
        inventory = embedding_inventory(conn)
        if inventory["status"] != "indexed":
            return [], inventory

        from .model_clients import OpenAICompatibleClient

        client = OpenAICompatibleClient.from_env()
        model_status = client.capability_status("embedding")
        status = {
            **model_status,
            "indexed_model": inventory.get("model"),
            "indexed_dims": inventory.get("dims"),
            "indexed_count": inventory.get("count"),
        }
        if model_status["status"] != "configured":
            return [], status
        if model_status.get("model") != inventory.get("model"):
            status["status"] = "model_mismatch"
            status["fallback"] = "sqlite_fts5_bm25_alias_rrf"
            return [], status

        result = client.embed_texts([question], dimensions=int(inventory.get("dims") or 0) or None)
        if result["status"] != "succeeded":
            return [], {**status, "status": result["status"], "error": result.get("error")}
        query_vector = normalize_embedding((result.get("embeddings") or [None])[0])
        if not query_vector:
            return [], {**status, "status": "invalid_query_embedding"}
        if len(query_vector) != int(inventory.get("dims") or 0):
            return [], {
                **status,
                "status": "dimension_mismatch",
                "query_dims": len(query_vector),
            }

        rows = conn.execute(
            """
            SELECT
              c.id,
              c.book,
              c.chapter,
              c.page,
              c.excerpt,
              c.text,
              c.keywords_json,
              c.aliases_json,
              e.embedding_json
            FROM chunk_embeddings e
            JOIN chunks c ON c.id = e.chunk_id
            WHERE e.model = ? AND e.dims = ?
            """,
            (inventory["model"], inventory["dims"]),
        ).fetchall()
    finally:
        conn.close()

    hits: list[dict[str, Any]] = []
    for row in rows:
        item = sqlite_row_to_item(
            {
                "id": row["id"],
                "book": row["book"],
                "chapter": row["chapter"],
                "page": row["page"],
                "excerpt": row["excerpt"],
                "text": row["text"],
                "keywords_json": row["keywords_json"],
                "aliases_json": row["aliases_json"],
                "score": 0.0,
            },
            "dense_embedding",
        )
        if not within_allowed_books(item, allowed_books):
            continue
        try:
            embedding = json.loads(row["embedding_json"])
        except json.JSONDecodeError:
            continue
        score = dot_similarity(query_vector, embedding)
        if score <= 0:
            continue
        item["score"] = round(score, 6)
        hits.append(item)
    hits.sort(key=lambda item: (-item["score"], item["book_title"], item["page"], item["chunk_id"]))
    limit = max(top_k * 16, 80)
    hits = hits[:limit]
    for rank, item in enumerate(hits, start=1):
        item["source_rank"] = rank
    return hits, {**status, "status": "succeeded", "returned": len(hits)}


def load_alias_index(alias_path: Path | None) -> dict[str, list[dict[str, Any]]]:
    if not alias_path or not alias_path.exists():
        return {}
    try:
        raw = json.loads(alias_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    aliases = raw.get("aliases", raw)
    if not isinstance(aliases, dict):
        return {}
    return {str(alias): refs for alias, refs in aliases.items() if isinstance(refs, list)}


def alias_retrieve(
    index_path: Path | None,
    alias_path: Path | None,
    payload: dict[str, Any],
    question: str,
    top_k: int,
    allowed_books: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    exact_ids: dict[str, float] = {}
    token_ids: dict[str, float] = {}
    q_terms = set(query_terms(question))
    normalized_question = clean_text(question).lower()
    alias_index = load_alias_index(alias_path)

    for alias, refs in alias_index.items():
        normalized_alias = clean_text(alias)
        if not normalized_alias:
            continue
        if is_book_title_alias(normalized_alias, allowed_books):
            continue
        alias_terms = set(query_terms(normalized_alias))
        if normalized_alias.lower() in normalized_question:
            for ref in refs[:80]:
                chunk_id = str(ref.get("chunk_id") or "")
                if chunk_id:
                    exact_ids[chunk_id] = max(exact_ids.get(chunk_id, 0.0), float(ref.get("weight", 1.0)))
        elif alias_terms and alias_terms & q_terms:
            for ref in refs[:40]:
                chunk_id = str(ref.get("chunk_id") or "")
                if chunk_id:
                    token_ids[chunk_id] = max(token_ids.get(chunk_id, 0.0), float(ref.get("weight", 1.0)))

    exact_hits = hydrate_chunk_ids(index_path, payload, exact_ids, "alias_exact", allowed_books)[: max(top_k * 4, 16)]
    token_hits = hydrate_chunk_ids(index_path, payload, token_ids, "alias_token", allowed_books)[: max(top_k * 4, 16)]
    return exact_hits, token_hits


def hydrate_chunk_ids(
    index_path: Path | None,
    payload: dict[str, Any],
    weighted_ids: dict[str, float],
    reason: str,
    allowed_books: set[str],
) -> list[dict[str, Any]]:
    if not weighted_ids:
        return []
    items: list[dict[str, Any]] = []
    if index_path and index_path.exists():
        conn = sqlite3.connect(index_path)
        conn.row_factory = sqlite3.Row
        try:
            for chunk_id, weight in weighted_ids.items():
                row = conn.execute(
                    """
                    SELECT id, book, chapter, page, excerpt, text, keywords_json, aliases_json, ? AS score
                    FROM chunks
                    WHERE id = ?
                    """,
                    (weight, chunk_id),
                ).fetchone()
                if row:
                    item = sqlite_row_to_item(row, reason)
                    if within_allowed_books(item, allowed_books):
                        items.append(item)
        finally:
            conn.close()
    if not items:
        docs = {doc["chunk_id"]: doc for doc in payload_documents(payload)}
        for chunk_id, weight in weighted_ids.items():
            doc = docs.get(chunk_id)
            if doc and within_allowed_books(doc, allowed_books):
                item = dict(doc)
                item["score"] = weight
                item["reason"] = reason
                items.append(item)
    items.sort(key=lambda item: (-item["score"], item["book_title"], item["page"], item["chunk_id"]))
    for rank, item in enumerate(items, start=1):
        item["source_rank"] = rank
    return items


def reciprocal_rank_fusion(ranked_lists: list[tuple[str, list[dict[str, Any]], float]], k: int = 60) -> list[dict[str, Any]]:
    fused: dict[str, dict[str, Any]] = {}
    for source_name, items, weight in ranked_lists:
        for rank, item in enumerate(items, start=1):
            chunk_id = item.get("source_chunk_id") or item["chunk_id"]
            target = fused.setdefault(
                chunk_id,
                {
                    **item,
                    "score": 0.0,
                    "reasons": [],
                    "source_scores": {},
                },
            )
            if target.get("source_type") != "chunk" and item.get("source_type") == "chunk":
                score = target["score"]
                reasons = target["reasons"]
                source_scores = target["source_scores"]
                target.clear()
                target.update({**item, "score": score, "reasons": reasons, "source_scores": source_scores})
            target["score"] += weight / (k + rank)
            target["source_scores"][source_name] = item.get("score", 0.0)
            if item.get("reason") and item["reason"] not in target["reasons"]:
                target["reasons"].append(item["reason"])
    output = list(fused.values())
    output.sort(key=lambda item: (-item["score"], item["book_title"], item["page"], item["chunk_id"]))
    return output


def longest_cjk_substring_match(question: str, text: str, min_len: int = 4, max_len: int = 12) -> tuple[int, int]:
    compact_text = re.sub(r"\s+", "", clean_text(text))
    if not compact_text:
        return 0, -1
    best = 0
    best_pos = -1
    for run in CJK_RUN_RE.findall(re.sub(r"\s+", "", clean_text(question))):
        upper = min(max_len, len(run))
        for size in range(upper, min_len - 1, -1):
            if size <= best:
                break
            for index in range(0, len(run) - size + 1):
                position = compact_text.find(run[index : index + size])
                if position >= 0:
                    best = size
                    best_pos = position
                    break
    return best, best_pos


def apply_specificity_boost(items: list[dict[str, Any]], question: str) -> list[dict[str, Any]]:
    boosted: list[dict[str, Any]] = []
    for item in items:
        candidate = dict(item)
        match_len, match_pos = longest_cjk_substring_match(
            question,
            " ".join([candidate.get("chapter", ""), candidate.get("excerpt", ""), candidate.get("text", "")]),
        )
        if match_len >= 8 and 0 <= match_pos <= 160:
            boost = 0.075
        elif match_len >= 6 and 0 <= match_pos <= 160:
            boost = 0.065
        elif match_len >= 8:
            boost = 0.035
        elif match_len >= 6:
            boost = 0.025
        elif match_len >= 4 and 0 <= match_pos <= 160:
            boost = 0.024
        elif match_len >= 4:
            boost = 0.012
        else:
            boost = 0.0
        if boost:
            candidate["score"] = float(candidate["score"]) + boost
            source_scores = dict(candidate.get("source_scores", {}))
            source_scores["specific_phrase"] = round(boost, 6)
            candidate["source_scores"] = source_scores
        boosted.append(candidate)
    boosted.sort(key=lambda item: (-item["score"], item["book_title"], item["page"], item["chunk_id"]))
    return boosted


def diversify_by_book_page(items: list[dict[str, Any]], top_k: int, required_books: set[str] | None = None) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    remaining = [dict(item) for item in items]
    book_counts: Counter[str] = Counter()
    page_counts: Counter[tuple[str, int]] = Counter()
    for required_book in sorted(required_books or set()):
        if len(selected) >= top_k:
            break
        best_index = next(
            (
                index
                for index, item in enumerate(remaining)
                if normalize_book_title(item.get("book_title", "")) == required_book
            ),
            None,
        )
        if best_index is None:
            continue
        chosen = remaining.pop(best_index)
        chosen["score"] = round(float(chosen["score"]), 6)
        chosen["reason"] = "+".join(chosen.get("reasons", [])) or chosen.get("reason", "retrieval")
        selected.append(chosen)
        book_counts[chosen.get("book_title", "")] += 1
        page_counts[(chosen.get("book_title", ""), int(chosen.get("page") or 0))] += 1
    while remaining and len(selected) < top_k:
        best_index = 0
        best_value = float("-inf")
        for index, item in enumerate(remaining):
            book = item.get("book_title", "")
            page_key = (book, int(item.get("page") or 0))
            penalty = 1.0 + (0.18 * book_counts[book]) + (0.32 * page_counts[page_key])
            value = float(item["score"]) / penalty
            if value > best_value:
                best_index = index
                best_value = value
        chosen = remaining.pop(best_index)
        chosen["score"] = round(float(chosen["score"]), 6)
        chosen["reason"] = "+".join(chosen.get("reasons", [])) or chosen.get("reason", "retrieval")
        selected.append(chosen)
        book_counts[chosen.get("book_title", "")] += 1
        page_counts[(chosen.get("book_title", ""), int(chosen.get("page") or 0))] += 1
    return selected


def retrieve_evidence(
    payload: dict[str, Any],
    question: str,
    top_k: int = 5,
    index_path: Path | None = None,
    alias_path: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Retrieve evidence using SQLite FTS5 when present, with payload fallback."""

    requested = max(1, top_k)
    payload_books = payload_allowed_books(payload)
    mentioned_books = {book for book in payload_books if book and book in clean_text(question)}
    allowed_books = query_selected_books(question, payload_books)
    stripped_question = strip_book_titles_from_question(question, payload_books)
    content_question = expand_domain_query(stripped_question)
    index_hits = sqlite_retrieve(index_path, content_question, requested, allowed_books) if index_path else []
    embedding_hits, embedding_status = dense_embedding_retrieve(index_path, content_question, requested, allowed_books)
    local_semantic_hits, local_semantic_status = local_semantic_retrieve(
        index_path,
        payload,
        content_question,
        requested,
        allowed_books,
    )
    alias_exact, alias_token = alias_retrieve(index_path, alias_path, payload, content_question, requested, allowed_books)
    payload_hits = [
        item
        for item in fallback_retrieve(payload, content_question, requested * 4)
        if within_allowed_books(item, allowed_books)
    ]

    fused = apply_specificity_boost(
        reciprocal_rank_fusion(
            [
                ("alias_exact", alias_exact, 1.25),
                ("dense_embedding", embedding_hits, 1.08),
                ("sqlite_fts_bm25", index_hits, 1.0),
                ("local_semantic_vector", local_semantic_hits, 0.82),
                ("alias_token", alias_token, 0.72),
                ("payload_lexical", payload_hits, 0.55),
            ]
        ),
        content_question,
    )
    quality_filtered = [item for item in fused if not is_low_value_evidence(item, question)]
    diversified = diversify_by_book_page(
        quality_filtered or fused,
        requested,
        mentioned_books if len(mentioned_books) > 1 else set(),
    )
    pipeline = {
        "retriever": (
            "sqlite_fts5_bm25_alias_dense_rrf"
            if index_hits and embedding_hits
            else "sqlite_fts5_bm25_alias_local_semantic_rrf"
            if index_hits and local_semantic_hits
            else "sqlite_fts5_bm25_alias_rrf"
            if index_hits
            else "payload_alias_local_semantic_fallback"
            if local_semantic_hits
            else "payload_alias_lexical_fallback"
        ),
        "index_path": str(index_path) if index_path and index_path.exists() else None,
        "alias_path": str(alias_path) if alias_path and alias_path.exists() else None,
        "content_query": content_question,
        "book_title_terms_removed": stripped_question != clean_text(question),
        "query_expanded": content_question != stripped_question,
        "sources": {
            "sqlite_fts_bm25": len(index_hits),
            "dense_embedding": len(embedding_hits),
            "local_semantic_vector": len(local_semantic_hits),
            "alias_exact": len(alias_exact),
            "alias_token": len(alias_token),
            "payload_lexical": len(payload_hits),
        },
        "embedding": embedding_status,
        "local_semantic": local_semantic_status,
        "chunk_contract": CHUNK_CONTRACT,
        "fusion": "reciprocal_rank_fusion",
        "diversity": "book_page_penalty",
        "top_k": requested,
    }
    return diversified, pipeline
