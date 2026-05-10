"""Deterministic section-summary tree builder for PointPoint.

The output is a private runtime artifact derived from local textbook chunks or
canonical content JSONL. It intentionally stores compact extractive summaries
and IDs instead of full chunk text so downstream retrieval, compression, and
future LLM summarizers have a stable contract to build on.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Literal


SCHEMA_VERSION = "pointpoint-section-summary-tree/v0.1"
ARTIFACT_TYPE = "section_summary_tree"

InputFormat = Literal["auto", "chunks", "canonical"]

CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+")
ASCII_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_+-]{1,}")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
CHAPTER_LINE_RE = re.compile(
    r"(?:^|\n)\s*(第[一二三四五六七八九十百零〇\d]+[章篇])"
    r"[\s\u2002\u3000|｜·．.\-—]*([^\d\n。；：:()（）]{0,28})"
)
SECTION_AFTER_CHAPTER_RE = re.compile(r"第[一二三四五六七八九十百零〇\d]+节.*$")
INVALID_CHAPTER_FRAGMENT_RE = re.compile(r"第[一二三四五六七八九十百零〇\d]+章的")
CHAPTER_NUMBER_RE = re.compile(r"^(第[一二三四五六七八九十百零〇\d]+章)(?:\s+(.+))?$")
CHAPTER_TITLE_FRAGMENT_RE = re.compile(r"(已介绍|介绍了|包括|参见|见本|上述|部分常见|[“”\"'])")
CHAPTER_NUMBER_VALUE_RE = re.compile(r"^第([一二三四五六七八九十百零〇\d]+)章")
INTRO_CHAPTER_RE = re.compile(r"(^|\n)(绪论|总论|导论)(\s|$)")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?；;])\s+|\n+")

CJK_STOPWORDS = {
    "一个",
    "一种",
    "一些",
    "以及",
    "可以",
    "进行",
    "主要",
    "包括",
    "具有",
    "由于",
    "因此",
    "这些",
    "形成",
    "发生",
    "出现",
    "教材",
    "医学",
    "全国",
    "高等",
    "学校",
    "人民",
    "卫生",
    "出版",
    "出版社",
    "主编",
    "副主",
    "责任编辑",
    "数字",
    "编辑",
    "第版",
    "局部",
    "解剖",
    "病理",
}

LOW_VALUE_RE = re.compile(
    r"(ISBN|标准书号|版权所有|出版发行|责任编辑|责任校对|印刷|版次|印次|"
    r"定价|购书热线|人民卫生出版社|前言|目录|主\s*编|副主编)"
)


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    source_id: str
    source_title: str
    display_title: str
    file_path: str
    chapter: str
    page: int
    chunk_index: int
    text: str
    char_count: int
    line_number: int
    input_kind: str


@dataclass
class NodeBucket:
    node_id: str
    level: str
    title: str
    book_key: str
    chapter_key: str = ""
    page: int | None = None
    chunks: list[Chunk] = field(default_factory=list)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stable_id(*parts: Any, prefix: str = "") -> str:
    raw = "|".join(str(part) for part in parts).encode("utf-8", "ignore")
    digest = hashlib.sha1(raw).hexdigest()[:16]
    return f"{prefix}{digest}" if prefix else digest


def file_sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def clean_text(value: Any) -> str:
    text = str(value or "")
    text = CONTROL_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_book_title(book: str) -> str:
    title = clean_text(book)
    title = re.sub(r"^\d+[_\-\s]+", "", title)
    return title.strip() or title


def parse_include_books(value: str | Iterable[str] | None) -> set[str]:
    if value is None:
        return set()
    if isinstance(value, str):
        parts = re.split(r"[,，]", value)
    else:
        parts = list(value)
    return {clean_text(part) for part in parts if clean_text(part)}


def matches_include(book: str, include_books: set[str]) -> bool:
    if not include_books:
        return True
    candidates = {book, normalize_book_title(book)}
    return any(token in candidate for token in include_books for candidate in candidates)


def iter_jsonl(path: Path) -> Iterator[tuple[int, dict[str, Any]]]:
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(payload, dict):
                raise ValueError(f"{path}:{line_number}: expected object record")
            yield line_number, payload


def detect_input_format(path: Path, requested: InputFormat) -> Literal["chunks", "canonical"]:
    if requested != "auto":
        return requested
    for _, record in iter_jsonl(path):
        if record.get("kind") in {"canonical_chunk", "source_manifest", "artifact_version"}:
            return "canonical"
        return "chunks"
    raise ValueError(f"{path} is empty")


def extract_chapter_heading(text: str) -> str:
    if INVALID_CHAPTER_FRAGMENT_RE.search(text or ""):
        return ""
    chapter_match = CHAPTER_LINE_RE.search(text or "")
    if chapter_match:
        chapter_number = clean_text(chapter_match.group(1))
        chapter_title = clean_text(chapter_match.group(2))
        chapter_title = SECTION_AFTER_CHAPTER_RE.sub("", chapter_title)
        chapter_title = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", chapter_title)
        chapter_title = chapter_title.strip(" \t|｜:：-—()（）")
        return clean_text(f"{chapter_number} {chapter_title}")[:80] if chapter_title else chapter_number
    return ""


def infer_chapter(text: str, fallback: str) -> str:
    chapter_heading = extract_chapter_heading(text)
    if chapter_heading:
        return chapter_heading
    intro_match = INTRO_CHAPTER_RE.search(text or "")
    if intro_match:
        return clean_text(intro_match.group(2))[:80]
    return fallback or "未识别章节"


def normalize_chapter(raw_chapter: Any, text: str, fallback: str) -> str:
    chapter = clean_text(raw_chapter)
    if chapter in {"绪论", "总论", "导论", "未识别章节"}:
        return chapter
    if chapter:
        chapter_heading = extract_chapter_heading(chapter)
        if chapter_heading:
            return chapter_heading
    return infer_chapter(text, fallback)


def source_key(title: str, file_path: str = "") -> str:
    return stable_id(normalize_book_title(title), file_path, prefix="src-")


def chunk_from_raw(
    raw: dict[str, Any],
    *,
    line_number: int,
    chapter_fallback: str,
) -> Chunk | None:
    source_title = clean_text(raw.get("book") or raw.get("bookTitle") or raw.get("book_title") or "")
    text = clean_text(raw.get("text") or raw.get("excerpt") or "")
    if not source_title or not text:
        return None
    file_path = clean_text(raw.get("file") or raw.get("file_path") or "")
    page = int(raw.get("page") or 0)
    chunk_index = int(raw.get("chunk_index") or raw.get("chunkIndex") or 0)
    chapter = normalize_chapter(raw.get("chapter"), text, chapter_fallback)
    chunk_id = clean_text(raw.get("id") or stable_id(source_title, page, chunk_index, text[:120], prefix="raw-"))
    return Chunk(
        chunk_id=chunk_id,
        source_id=source_key(source_title, file_path),
        source_title=source_title,
        display_title=normalize_book_title(source_title),
        file_path=file_path,
        chapter=chapter,
        page=page,
        chunk_index=chunk_index,
        text=text,
        char_count=int(raw.get("char_count") or len(text)),
        line_number=line_number,
        input_kind="textbook_chunk",
    )


def chunk_from_canonical(raw: dict[str, Any], *, line_number: int, chapter_fallback: str) -> Chunk | None:
    if raw.get("kind") != "canonical_chunk":
        return None
    source_title = clean_text(raw.get("source_title") or raw.get("source", {}).get("title") or "")
    text = clean_text(raw.get("text") or "")
    if not source_title or not text:
        return None
    source = raw.get("source") or {}
    provenance = raw.get("provenance") or {}
    file_path = clean_text(source.get("file_path") or provenance.get("source", {}).get("file_path") or "")
    page = int(raw.get("page") or 0)
    chunk_index = int(raw.get("chunk_index") or 0)
    return Chunk(
        chunk_id=clean_text(raw.get("chunk_id") or stable_id(source_title, page, chunk_index, text[:120], prefix="chk-")),
        source_id=clean_text(raw.get("source_id") or source_key(source_title, file_path)),
        source_title=source_title,
        display_title=normalize_book_title(source_title),
        file_path=file_path,
        chapter=normalize_chapter(raw.get("chapter"), text, chapter_fallback),
        page=page,
        chunk_index=chunk_index,
        text=text,
        char_count=int(raw.get("char_count") or len(text)),
        line_number=line_number,
        input_kind="canonical_chunk",
    )


def load_chunks(
    input_path: Path,
    *,
    input_format: InputFormat = "auto",
    include_books: set[str] | None = None,
    limit: int = 0,
) -> tuple[list[Chunk], dict[str, Any]]:
    include_books = include_books or set()
    resolved_format = detect_input_format(input_path, input_format)
    chunks: list[Chunk] = []
    chapter_by_book: dict[str, str] = defaultdict(lambda: "未识别章节")
    total_records = 0
    skipped_records = 0
    kind_counts: Counter[str] = Counter()

    for line_number, raw in iter_jsonl(input_path):
        total_records += 1
        kind_counts[str(raw.get("kind") or "textbook_chunk")] += 1
        if resolved_format == "canonical":
            source_title = clean_text(raw.get("source_title") or raw.get("source", {}).get("title") or "")
            chunk = chunk_from_canonical(raw, line_number=line_number, chapter_fallback=chapter_by_book[source_title])
        else:
            source_title = clean_text(raw.get("book") or raw.get("bookTitle") or raw.get("book_title") or "")
            chunk = chunk_from_raw(raw, line_number=line_number, chapter_fallback=chapter_by_book[source_title])
        if chunk is None:
            skipped_records += 1
            continue
        if not matches_include(chunk.source_title, include_books):
            skipped_records += 1
            continue
        chapter_by_book[chunk.source_title] = chunk.chapter
        chunks.append(chunk)
        if limit and len(chunks) >= limit:
            break

    if not chunks:
        raise ValueError("No chunk records matched the requested input and filters.")

    stats = {
        "input_path": str(input_path),
        "input_format": resolved_format,
        "input_sha1": file_sha1(input_path),
        "total_records_scanned": total_records,
        "chunk_records_loaded": len(chunks),
        "skipped_records": skipped_records,
        "input_kind_counts": dict(sorted(kind_counts.items())),
        "include_books": sorted(include_books),
        "limit": limit,
    }
    return chunks, stats


def cjk_ngrams(text: str, min_n: int = 2, max_n: int = 4) -> list[str]:
    terms: list[str] = []
    for run in CJK_RUN_RE.findall(text):
        length = len(run)
        for size in range(min_n, max_n + 1):
            if length < size:
                continue
            terms.extend(run[index : index + size] for index in range(0, length - size + 1))
    return terms


def keywords_for_text(text: str, *, limit: int = 14) -> list[str]:
    counts: Counter[str] = Counter()
    normalized = clean_text(text).lower()
    for token in cjk_ngrams(normalized):
        if token in CJK_STOPWORDS or token.isdigit():
            continue
        counts[token] += 1
    for token in ASCII_TOKEN_RE.findall(normalized):
        if len(token) >= 3:
            counts[token] += 2
    return [token for token, _ in counts.most_common(limit)]


def split_sentences(text: str) -> list[str]:
    sentences: list[str] = []
    for piece in SENTENCE_SPLIT_RE.split(text):
        sentence = clean_text(piece)
        if len(sentence) < 12:
            continue
        if LOW_VALUE_RE.search(sentence) and len(sentence) < 90:
            continue
        sentences.append(sentence)
    if not sentences and clean_text(text):
        sentences.append(clean_text(text)[:220])
    return sentences


def sentence_score(sentence: str, keywords: list[str], order: int) -> float:
    score = 0.0
    for keyword in keywords[:24]:
        if keyword and keyword in sentence:
            score += 1.0 + min(len(keyword), 4) * 0.15
    if 30 <= len(sentence) <= 180:
        score += 1.0
    if LOW_VALUE_RE.search(sentence):
        score -= 3.0
    score += max(0.0, 0.6 - order * 0.01)
    return score


def extractive_summary(chunks: list[Chunk], *, max_chars: int, max_sentences: int) -> str:
    text = "\n".join(chunk.text for chunk in chunks)
    keywords = keywords_for_text(text, limit=24)
    candidates: list[tuple[float, int, str]] = []
    seen: set[str] = set()
    for order, sentence in enumerate(split_sentences(text)):
        normalized = sentence[:120]
        if normalized in seen:
            continue
        seen.add(normalized)
        candidates.append((sentence_score(sentence, keywords, order), order, sentence))
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))

    selected = sorted(candidates[:max_sentences], key=lambda item: item[1])
    output: list[str] = []
    length = 0
    for _, _, sentence in selected:
        sentence = sentence[: max_chars // max_sentences + 120].rstrip()
        separator = " " if output else ""
        if length + len(separator) + len(sentence) > max_chars:
            remaining = max_chars - length - len(separator)
            if remaining > 20:
                output.append(separator + sentence[:remaining].rstrip())
            break
        output.append(separator + sentence)
        length += len(separator) + len(sentence)
    return "".join(output).strip()


def chunk_representativeness(chunk: Chunk, keywords: list[str], first_page: int) -> float:
    text = chunk.text
    score = math.log1p(max(chunk.char_count, len(text)))
    for keyword in keywords[:24]:
        if keyword in text:
            score += 1.4
    if LOW_VALUE_RE.search(text):
        score -= 4.0
    if chunk.page == first_page:
        score += 0.4
    return score


def representative_chunk_ids(chunks: list[Chunk], keywords: list[str], *, limit: int = 6) -> list[str]:
    if not chunks:
        return []
    first_page = min(chunk.page for chunk in chunks)
    scored = sorted(
        chunks,
        key=lambda chunk: (
            -chunk_representativeness(chunk, keywords, first_page),
            chunk.page,
            chunk.chunk_index,
            chunk.chunk_id,
        ),
    )
    selected: list[str] = []
    seen: set[str] = set()
    for chunk in scored:
        if chunk.chunk_id in seen:
            continue
        seen.add(chunk.chunk_id)
        selected.append(chunk.chunk_id)
        if len(selected) >= limit:
            break
    return selected


def compression_signal(input_chars: int, summary: str, *, target_ratio: float = 0.30) -> dict[str, Any]:
    summary_chars = len(summary)
    ratio = round(summary_chars / input_chars, 4) if input_chars else 0.0
    return {
        "input_chars": input_chars,
        "summary_chars": summary_chars,
        "compression_ratio": ratio,
        "target_ratio": target_ratio,
        "target_met": ratio <= target_ratio if input_chars else True,
        "method": "deterministic_extractive_frequency_v0",
    }


def llm_ready_fields(node_id: str, chunk_ids: list[str]) -> dict[str, Any]:
    return {
        "status": "not_run",
        "prompt_contract": "pointpoint.section_summary.v1",
        "node_id": node_id,
        "input_chunk_ids": chunk_ids,
        "planned_outputs": [
            "abstractive_summary",
            "canonical_keywords",
            "teaching_focus",
            "misconception_risks",
            "compression_rationale",
        ],
    }


def node_payload(bucket: NodeBucket, *, max_chars: int, max_sentences: int, child_count: int = 0) -> dict[str, Any]:
    chunks = sorted(bucket.chunks, key=lambda chunk: (chunk.page, chunk.chunk_index, chunk.chunk_id))
    input_chars = sum(chunk.char_count for chunk in chunks)
    text = "\n".join(chunk.text for chunk in chunks)
    keywords = keywords_for_text(text)
    summary = extractive_summary(chunks, max_chars=max_chars, max_sentences=max_sentences)
    chunk_ids = representative_chunk_ids(chunks, keywords)
    pages = sorted({chunk.page for chunk in chunks if chunk.page})
    payload: dict[str, Any] = {
        "id": bucket.node_id,
        "level": bucket.level,
        "title": bucket.title,
        "chunk_count": len(chunks),
        "char_count": input_chars,
        "summary": summary,
        "keywords": keywords,
        "representative_chunk_ids": chunk_ids,
        "compression_signal": compression_signal(input_chars, summary),
        "llm_ready": llm_ready_fields(bucket.node_id, chunk_ids),
    }
    if child_count:
        payload["child_count"] = child_count
    if pages:
        payload["page_start"] = pages[0]
        payload["page_end"] = pages[-1]
        payload["page_count"] = len(pages)
    if bucket.page is not None:
        payload["page"] = bucket.page
    return payload


def is_good_chapter_title(title: str) -> bool:
    match = CHAPTER_NUMBER_RE.match(title)
    if not match:
        return title in {"绪论", "总论", "导论", "未识别章节"}
    suffix = clean_text(match.group(2) or "")
    if not suffix:
        return False
    if len(suffix) > 18:
        return False
    return not CHAPTER_TITLE_FRAGMENT_RE.search(suffix)


def build_chapter_aliases(chunks: list[Chunk]) -> dict[tuple[str, str], str]:
    by_book_number: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    for chunk in chunks:
        match = CHAPTER_NUMBER_RE.match(chunk.chapter or "")
        if match:
            by_book_number[(chunk.display_title, match.group(1))][chunk.chapter] += 1

    aliases: dict[tuple[str, str], str] = {}
    for (book_title, _chapter_number), counts in by_book_number.items():
        titles = list(counts)
        good_titles = [title for title in titles if is_good_chapter_title(title)]
        if good_titles:
            canonical = sorted(good_titles, key=lambda title: (-counts[title], len(title), title))[0]
        else:
            canonical = sorted(titles, key=lambda title: (-counts[title], len(title), title))[0]
        for title in titles:
            aliases[(book_title, title)] = canonical
    return aliases


def chinese_number_value(value: str) -> int:
    value = value.strip()
    if value.isdigit():
        return int(value)
    digits = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
    if "百" in value:
        left, _, right = value.partition("百")
        hundreds = digits.get(left, 1 if not left else 0)
        return hundreds * 100 + chinese_number_value(right or "零")
    if "十" in value:
        left, _, right = value.partition("十")
        tens = digits.get(left, 1 if not left else 0)
        ones = digits.get(right, 0) if right else 0
        return tens * 10 + ones
    return digits.get(value, 0)


def chapter_sort_key(title: str, first_page: int) -> tuple[int, int, str]:
    if title == "未识别章节":
        return (0, first_page, title)
    if title in {"绪论", "总论", "导论"}:
        return (1, first_page, title)
    match = CHAPTER_NUMBER_VALUE_RE.match(title)
    if match:
        return (10 + chinese_number_value(match.group(1)), first_page, title)
    return (500, first_page, title)


def build_tree_from_chunks(chunks: list[Chunk]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    chunks = sorted(chunks, key=lambda chunk: (chunk.display_title, chunk.page, chunk.chunk_index, chunk.chunk_id))
    chapter_aliases = build_chapter_aliases(chunks)
    by_book: dict[str, list[Chunk]] = defaultdict(list)
    for chunk in chunks:
        by_book[chunk.display_title].append(chunk)

    books: list[dict[str, Any]] = []
    stats_by_book: dict[str, Any] = {}
    for book_key in sorted(by_book):
        book_chunks = by_book[book_key]
        source_title = book_chunks[0].source_title
        book_bucket = NodeBucket(
            node_id=stable_id(book_key, "book", prefix="book-"),
            level="book",
            title=book_key,
            book_key=book_key,
            chunks=book_chunks,
        )
        by_chapter: dict[str, list[Chunk]] = defaultdict(list)
        for chunk in book_chunks:
            chapter_title = chapter_aliases.get((book_key, chunk.chapter), chunk.chapter or "未识别章节")
            by_chapter[chapter_title].append(chunk)

        chapter_items: list[tuple[int, str, list[Chunk]]] = []
        for chapter_title, chapter_chunks in by_chapter.items():
            first_page = min(chunk.page for chunk in chapter_chunks)
            chapter_items.append((first_page, chapter_title, chapter_chunks))
        chapter_items.sort(key=lambda item: chapter_sort_key(item[1], item[0]))

        chapter_nodes: list[dict[str, Any]] = []
        for _, chapter_title, chapter_chunks in chapter_items:
            chapter_id = stable_id(book_key, chapter_title, "chapter", prefix="chapter-")
            chapter_bucket = NodeBucket(
                node_id=chapter_id,
                level="chapter",
                title=chapter_title,
                book_key=book_key,
                chapter_key=chapter_title,
                chunks=chapter_chunks,
            )
            by_page: dict[int, list[Chunk]] = defaultdict(list)
            for chunk in chapter_chunks:
                by_page[chunk.page].append(chunk)
            page_nodes: list[dict[str, Any]] = []
            for page in sorted(by_page):
                page_chunks = by_page[page]
                page_bucket = NodeBucket(
                    node_id=stable_id(book_key, chapter_title, page, "page", prefix="page-"),
                    level="page",
                    title=f"p.{page}",
                    book_key=book_key,
                    chapter_key=chapter_title,
                    page=page,
                    chunks=page_chunks,
                )
                page_nodes.append(node_payload(page_bucket, max_chars=260, max_sentences=2))
            chapter_node = node_payload(
                chapter_bucket,
                max_chars=440,
                max_sentences=3,
                child_count=len(page_nodes),
            )
            chapter_node["pages"] = page_nodes
            chapter_nodes.append(chapter_node)

        book_node = node_payload(
            book_bucket,
            max_chars=560,
            max_sentences=4,
            child_count=len(chapter_nodes),
        )
        book_node["source_title"] = source_title
        book_node["source_id"] = book_chunks[0].source_id
        book_node["file_path"] = book_chunks[0].file_path
        book_node["chapters"] = chapter_nodes
        books.append(book_node)
        stats_by_book[book_key] = {
            "source_title": source_title,
            "source_id": book_chunks[0].source_id,
            "file_path": book_chunks[0].file_path,
            "chunk_count": len(book_chunks),
            "chapter_count": len(chapter_nodes),
            "page_count": len({chunk.page for chunk in book_chunks if chunk.page}),
            "char_count": sum(chunk.char_count for chunk in book_chunks),
        }

    aggregate = {
        "book_count": len(books),
        "chapter_count": sum(len(book.get("chapters", [])) for book in books),
        "page_count": sum(
            len(chapter.get("pages", []))
            for book in books
            for chapter in book.get("chapters", [])
        ),
        "chunk_count": len(chunks),
        "char_count": sum(chunk.char_count for chunk in chunks),
        "by_book": stats_by_book,
    }
    return books, aggregate


def artifact_compression_signal(books: list[dict[str, Any]], input_chars: int) -> dict[str, Any]:
    book_summary_chars = sum(len(str(book.get("summary") or "")) for book in books)
    chapter_summary_chars = sum(
        len(str(chapter.get("summary") or ""))
        for book in books
        for chapter in book.get("chapters", [])
    )
    page_summary_chars = sum(
        len(str(page.get("summary") or ""))
        for book in books
        for chapter in book.get("chapters", [])
        for page in chapter.get("pages", [])
    )
    all_summary_chars = book_summary_chars + chapter_summary_chars + page_summary_chars
    return {
        "input_chars": input_chars,
        "book_summary_chars": book_summary_chars,
        "chapter_summary_chars": chapter_summary_chars,
        "page_summary_chars": page_summary_chars,
        "all_summary_chars": all_summary_chars,
        "book_level_ratio": round(book_summary_chars / input_chars, 4) if input_chars else 0.0,
        "chapter_level_ratio": round(chapter_summary_chars / input_chars, 4) if input_chars else 0.0,
        "page_level_ratio": round(page_summary_chars / input_chars, 4) if input_chars else 0.0,
        "tree_ratio": round(all_summary_chars / input_chars, 4) if input_chars else 0.0,
        "target_ratio": 0.30,
        "book_level_target_met": (book_summary_chars / input_chars) <= 0.30 if input_chars else True,
        "chapter_level_target_met": (chapter_summary_chars / input_chars) <= 0.30 if input_chars else True,
    }


def build_summary_tree(
    input_path: Path,
    *,
    output_path: Path | None = None,
    input_format: InputFormat = "auto",
    include_books: set[str] | None = None,
    limit: int = 0,
) -> dict[str, Any]:
    chunks, input_stats = load_chunks(
        input_path,
        input_format=input_format,
        include_books=include_books or set(),
        limit=limit,
    )
    books, aggregate_stats = build_tree_from_chunks(chunks)
    artifact_id = stable_id(
        SCHEMA_VERSION,
        input_stats["input_sha1"],
        input_stats["input_format"],
        ",".join(input_stats["include_books"]),
        limit,
        prefix="summary-tree-",
    )
    artifact = {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": ARTIFACT_TYPE,
        "artifact_id": artifact_id,
        "created_at": utc_now(),
        "source": {
            **input_stats,
            "output_path": str(output_path) if output_path else None,
            "privacy_boundary": "private_runtime_textbook_derived",
        },
        "source_stats": aggregate_stats,
        "compression_signal": artifact_compression_signal(books, aggregate_stats["char_count"]),
        "summary_method": {
            "name": "deterministic_extractive_frequency_v0",
            "deterministic": True,
            "uses_llm": False,
            "notes": "Scores source sentences with local keyword frequency and stable tie-breakers.",
        },
        "future_llm_ready": {
            "status": "not_run",
            "prompt_contract": "pointpoint.section_summary.v1",
            "input_fields": [
                "schema_version",
                "node.id",
                "node.level",
                "node.title",
                "node.representative_chunk_ids",
                "node.summary",
                "node.keywords",
                "node.compression_signal",
            ],
            "planned_outputs": [
                "abstractive_summary",
                "canonical_keywords",
                "concept_relations",
                "teaching_focus",
                "compression_rationale",
            ],
        },
        "books": books,
    }
    return artifact


def write_summary_tree(path: Path, artifact: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def validate_summary_tree(artifact: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if artifact.get("schema_version") != SCHEMA_VERSION:
        errors.append("unsupported schema_version")
    if artifact.get("artifact_type") != ARTIFACT_TYPE:
        errors.append("unsupported artifact_type")
    books = artifact.get("books")
    if not isinstance(books, list) or not books:
        errors.append("books must be a non-empty list")
        return errors
    required_node_fields = {
        "id",
        "level",
        "title",
        "chunk_count",
        "char_count",
        "summary",
        "keywords",
        "representative_chunk_ids",
        "compression_signal",
        "llm_ready",
    }
    for book in books:
        missing = required_node_fields - set(book)
        if missing:
            errors.append(f"book {book.get('id')} missing {sorted(missing)}")
        if not isinstance(book.get("chapters"), list):
            errors.append(f"book {book.get('id')} chapters must be list")
            continue
        for chapter in book.get("chapters", []):
            missing = required_node_fields - set(chapter)
            if missing:
                errors.append(f"chapter {chapter.get('id')} missing {sorted(missing)}")
            if not isinstance(chapter.get("pages"), list):
                errors.append(f"chapter {chapter.get('id')} pages must be list")
                continue
            for page in chapter.get("pages", []):
                missing = required_node_fields - set(page)
                if missing:
                    errors.append(f"page {page.get('id')} missing {sorted(missing)}")
    stats = artifact.get("source_stats") or {}
    if stats.get("chunk_count", 0) <= 0:
        errors.append("source_stats.chunk_count must be positive")
    return errors
