#!/usr/bin/env python3
"""Build a dependency-free PointPoint demo payload from local textbook chunks.

The output is intentionally compact: it keeps citation-ready short excerpts
instead of copying the full extracted textbook text into the web bundle.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_CHUNKS = Path("data/textbook_chunks.jsonl")
DEFAULT_MANIFEST = Path("data/textbook_manifest.json")
DEFAULT_IMAGES = Path("data/textbook_images.jsonl")
DEFAULT_OUTPUT = Path("web/data/pointpoint_demo.json")
TARGET_RATIO = 0.30
MAX_EXCERPT_CHARS = 128
MAX_DEMO_CHUNKS = 48
MAX_ATOMIC_EXCERPT_CHARS = 96
MAX_IMAGE_LINKS_PER_FIGURE = 5
NOISE_MARKERS = (
    "主编",
    "编委",
    "版权所有",
    "出版发行",
    "ISBN",
    "定价",
    "目录",
    "参考文献",
    "复习思考题",
    "扫码",
    "数字资源",
    "教育部",
    "主任委员",
    "前言",
)
TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2,6}|[A-Za-z][A-Za-z0-9_+-]{2,}")
GENERIC_STOPWORDS = {
    "joee",
    "pdf",
    "isbn",
    "app",
}
BOOK_COLORS = [
    "#2563eb",
    "#16a34a",
    "#dc2626",
    "#9333ea",
    "#ea580c",
    "#0891b2",
    "#4f46e5",
]


@dataclass(frozen=True)
class ConceptSpec:
    slug: str
    label: str
    node_type: str
    keywords: tuple[str, ...]
    decision_type: str = "merge"
    base_importance: float = 0.70
    reason_hint: str = ""


@dataclass
class ChunkHit:
    id: str
    book: str
    page: int
    chapter: str
    text: str
    excerpt: str
    keywords: list[str]
    score: float
    char_count: int


@dataclass
class ConceptEvidence:
    spec: ConceptSpec
    hits_by_book: dict[str, list[ChunkHit]] = field(default_factory=lambda: defaultdict(list))
    hit_counts_by_book: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    total_hits: int = 0


CONCEPTS: tuple[ConceptSpec, ...] = (
    ConceptSpec(
        "inflammation",
        "炎症",
        "pathology_process",
        ("炎症", "炎性", "渗出", "变质", "增生"),
        "merge",
        0.94,
        "当前输入教材中的炎症证据可压缩为一个形态变化、组织反应和教学解释共同支撑的节点。",
    ),
    ConceptSpec(
        "infection",
        "感染",
        "cross_book_topic",
        ("感染", "病原体", "传染源", "传播途径"),
        "merge",
        0.93,
        "当前输入教材围绕病原体、宿主反应和病变表现提供了可合并的感染证据。",
    ),
    ConceptSpec(
        "immune_response",
        "免疫反应",
        "mechanism",
        ("免疫", "抗原", "抗体", "细胞免疫", "体液免疫"),
        "merge",
        0.90,
        "免疫相关片段在当前输入教材中连接感染、损伤和组织反应，适合聚合为机制节点。",
    ),
    ConceptSpec(
        "fever",
        "发热",
        "pathophysiology",
        ("发热", "体温", "致热原", "发热激活物"),
        "merge",
        0.88,
        "发热证据可作为症状、机制和疾病场景之间的桥接节点。",
    ),
    ConceptSpec(
        "pneumonia",
        "肺炎",
        "disease_entity",
        ("肺炎", "支气管肺炎", "大叶性肺炎", "肺实变"),
        "merge",
        0.87,
        "肺炎在当前输入教材中同时承担疾病实体、病变表现和机制解释角色，可合并为专题节点。",
    ),
    ConceptSpec(
        "shock",
        "休克",
        "pathophysiology",
        ("休克", "微循环", "灌注不足", "有效循环血量"),
        "merge",
        0.89,
        "休克适合展示从循环功能到组织缺氧的跨书整合链条。",
    ),
    ConceptSpec(
        "hypoxia",
        "缺氧",
        "pathophysiology",
        ("缺氧", "氧分压", "低氧", "氧供"),
        "merge",
        0.88,
        "缺氧相关证据可把气体交换、组织供氧和病变后果归并成一个教学节点。",
    ),
    ConceptSpec(
        "circulation",
        "循环调节",
        "physiology_system",
        ("循环", "血压", "心输出量", "微循环"),
        "merge",
        0.82,
        "循环是连接解剖结构、生理功能和休克病理机制的骨架概念。",
    ),
    ConceptSpec(
        "respiration",
        "呼吸与气体交换",
        "physiology_system",
        ("呼吸", "肺通气", "气体交换", "氧合"),
        "merge",
        0.83,
        "呼吸系统节点把生理学功能、肺炎疾病和缺氧机制串联起来。",
    ),
    ConceptSpec(
        "coagulation",
        "凝血与血栓",
        "mechanism",
        ("凝血", "血栓", "纤维蛋白", "DIC"),
        "merge",
        0.80,
        "凝血与血栓证据在当前输入教材中反复出现，可合并为机制节点。",
    ),
    ConceptSpec(
        "edema",
        "水肿",
        "pathophysiology",
        ("水肿", "液体潴留", "组织液", "渗透压"),
        "merge",
        0.77,
        "水肿体现毛细血管、组织液和炎症渗出之间的跨学科对应。",
    ),
    ConceptSpec(
        "acid_base",
        "酸碱平衡紊乱",
        "pathophysiology",
        ("酸中毒", "碱中毒", "酸碱平衡", "pH"),
        "merge",
        0.78,
        "酸碱平衡用于把生理稳态和病理生理紊乱压缩成可追踪节点。",
    ),
    ConceptSpec(
        "tumor",
        "肿瘤",
        "disease_family",
        ("肿瘤", "癌", "良性肿瘤", "恶性肿瘤"),
        "merge",
        0.84,
        "肿瘤相关证据以形态、来源和良恶性区分为主，可聚合为疾病家族节点。",
    ),
    ConceptSpec(
        "bacteria",
        "细菌",
        "microbe",
        ("细菌", "革兰", "菌体", "毒素"),
        "merge",
        0.81,
        "细菌相关证据可作为病因、形态改变和疾病场景之间的病原学节点。",
    ),
    ConceptSpec(
        "virus",
        "病毒",
        "microbe",
        ("病毒", "核酸病毒", "病毒复制", "包膜"),
        "merge",
        0.81,
        "病毒节点可支撑肝炎、呼吸道感染和免疫反应的 citation RAG。",
    ),
    ConceptSpec(
        "hepatitis",
        "病毒性肝炎",
        "disease_entity",
        ("肝炎", "乙型肝炎", "甲型肝炎", "肝炎病毒"),
        "keep",
        0.76,
        "高价值疾病专题，当前输入证据不足以完全并入通用感染节点，应保留可追问入口。",
    ),
    ConceptSpec(
        "tuberculosis",
        "结核",
        "disease_entity",
        ("结核", "结核分枝杆菌", "结核病", "干酪样坏死"),
        "keep",
        0.75,
        "典型感染性疾病案例，保留为可追问专题节点。",
    ),
    ConceptSpec(
        "epithelium",
        "上皮组织",
        "structure",
        ("上皮", "腺上皮", "被覆上皮", "上皮细胞"),
        "keep",
        0.72,
        "上皮相关证据承载结构来源和病变来源，应保留单独教学入口。",
    ),
    ConceptSpec(
        "embryo",
        "胚胎发育",
        "development",
        ("胚胎", "胚层", "器官发生", "发育"),
        "keep",
        0.71,
        "发育相关证据是结构来源解释的一部分，不应被通用生长发育概念压扁。",
    ),
    ConceptSpec(
        "anatomical_location",
        "解剖定位",
        "structure",
        ("解剖", "毗邻", "筋膜", "间隙"),
        "keep",
        0.70,
        "局部解剖学的空间关系是教师讲授路径的一部分，应保留原书视角。",
    ),
)

REMOVE_SPECS: tuple[ConceptSpec, ...] = (
    ConceptSpec(
        "front_matter",
        "版次/编委/定价等前置信息",
        "noise",
        ("编委", "主编", "定价", "出版发行", "ISBN", "版权所有"),
        "remove",
        0.10,
        "属于出版元数据，不进入课程知识图谱。",
    ),
    ConceptSpec(
        "digital_resource",
        "扫码/数字资源提示",
        "noise",
        ("扫码", "APP", "数字资源", "二维码", "获取海量"),
        "remove",
        0.08,
        "属于学习平台入口提示，保留会污染医学概念图谱。",
    ),
    ConceptSpec(
        "index_only",
        "目录/索引碎片",
        "noise",
        ("目录", "索引", "参考文献", "本章小结", "复习思考题"),
        "remove",
        0.12,
        "对正文 RAG 价值低，作为候选节点移除。",
    ),
)

RELATION_HINTS: tuple[tuple[str, str, str, str], ...] = (
    ("infection", "inflammation", "causes", "感染常触发炎症反应。"),
    ("bacteria", "infection", "etiology", "细菌是感染性疾病的重要病原类别。"),
    ("virus", "infection", "etiology", "病毒是感染性疾病的重要病原类别。"),
    ("virus", "hepatitis", "example", "病毒性肝炎是病毒感染的高价值案例。"),
    ("bacteria", "tuberculosis", "example", "结核分枝杆菌支撑结核专题。"),
    ("immune_response", "infection", "modulates", "免疫反应决定感染结局和教学解释路径。"),
    ("immune_response", "inflammation", "modulates", "免疫与炎症在当前输入教材证据中共同出现。"),
    ("pneumonia", "infection", "example", "肺炎是感染、病原学和病理改变的交叉案例。"),
    ("pneumonia", "respiration", "affects", "肺炎影响呼吸与气体交换。"),
    ("respiration", "hypoxia", "mechanism", "气体交换障碍可导向缺氧。"),
    ("shock", "hypoxia", "leads_to", "休克通过灌注不足导致组织缺氧。"),
    ("shock", "circulation", "depends_on", "休克教学需要循环调节作为前置概念。"),
    ("coagulation", "shock", "complication", "凝血紊乱和微循环障碍可参与休克进展。"),
    ("edema", "inflammation", "manifestation", "炎症渗出和组织液改变可表现为水肿。"),
    ("acid_base", "hypoxia", "associated_with", "缺氧和代谢障碍常伴随酸碱平衡问题。"),
    ("tumor", "epithelium", "origin", "上皮来源肿瘤可连接结构来源和病变形态。"),
    ("embryo", "anatomical_location", "foundation", "胚胎发育和解剖定位共同支撑结构来源解释。"),
)


def normalize_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", "", text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_inline(text: str) -> str:
    return re.sub(r"\s+", " ", normalize_text(text)).strip()


def book_id(index: int) -> str:
    return f"book-{index:02d}"


def book_title(raw: str) -> str:
    return re.sub(r"^\d+[_-]?", "", raw).strip() or raw


def infer_chapter(text: str) -> str:
    patterns = (
        r"第[一二三四五六七八九十百\d]+章[^\n。；;]{0,32}",
        r"第[一二三四五六七八九十百\d]+节[^\n。；;]{0,32}",
    )
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return clean_inline(match.group(0))[:36]
    return "页内片段"


def matched_keywords(text: str, keywords: tuple[str, ...]) -> list[str]:
    return [keyword for keyword in keywords if keyword in text]


def likely_non_content_chunk(text: str, page: int) -> bool:
    marker_hits = sum(1 for marker in NOISE_MARKERS if marker in text)
    if marker_hits >= 2:
        return True
    if page <= 8 and marker_hits >= 1:
        return True
    if page <= 4 and ("全国高等学校" in text or "临床医学专业" in text):
        return True
    return False


def make_excerpt(text: str, keywords: tuple[str, ...], max_chars: int = MAX_EXCERPT_CHARS) -> str:
    compact = clean_inline(text)
    if not compact:
        return ""

    positions = [compact.find(keyword) for keyword in keywords if compact.find(keyword) >= 0]
    center = min(positions) if positions else 0
    start = max(0, center - max_chars // 3)
    end = min(len(compact), start + max_chars)
    start = max(0, end - max_chars)
    excerpt = compact[start:end].strip(" ，,。；;：:")
    if start > 0:
        excerpt = "..." + excerpt
    if end < len(compact):
        excerpt = excerpt + "..."
    return excerpt


def hit_score(text: str, page: int, keywords: tuple[str, ...]) -> float:
    hits = matched_keywords(text, keywords)
    if not hits:
        return 0.0
    score = float(len(hits) * 3)
    score += sum(min(text.count(keyword), 5) for keyword in hits)
    if page <= 8:
        score *= 0.55
    if len(clean_inline(text)) < 80:
        score *= 0.75
    return score


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SystemExit(f"Manifest not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_books(manifest: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    books = []
    by_raw = {}
    for index, item in enumerate(manifest.get("books", []), start=1):
        raw = item["book"]
        record = {
            "id": book_id(index),
            "title": book_title(raw),
            "rawTitle": raw,
            "pages": item.get("pages", item.get("processed_pages", 0)),
            "chunks": item.get("chunks", 0),
            "color": BOOK_COLORS[(index - 1) % len(BOOK_COLORS)],
        }
        books.append(record)
        by_raw[raw] = record
    return books, by_raw


def parse_include_books(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in re.split(r"[,，]", value) if item.strip()]


def book_matches(raw_title: str, title: str, filters: list[str]) -> bool:
    if not filters:
        return True
    return any(token in raw_title or token in title for token in filters)


def filter_books(
    books: list[dict[str, Any]],
    book_map: dict[str, dict[str, Any]],
    include_books: list[str],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    if not include_books:
        return books, book_map
    selected = [
        book
        for book in books
        if book_matches(book.get("rawTitle", ""), book.get("title", ""), include_books)
    ]
    if not selected:
        raise SystemExit(f"No books matched --include-books={','.join(include_books)}")
    selected_raw = {book["rawTitle"] for book in selected}
    return selected, {raw: record for raw, record in book_map.items() if raw in selected_raw}


def read_chunks(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise SystemExit(f"Chunks JSONL not found: {path}")

    chunks = []
    with path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Bad JSONL at {path}:{line_number}: {exc}") from exc
            record["text"] = normalize_text(record.get("text", ""))
            chunks.append(record)
    return chunks


def filter_chunks(chunks: list[dict[str, Any]], allowed_raw_books: set[str]) -> list[dict[str, Any]]:
    if not allowed_raw_books:
        return chunks
    return [chunk for chunk in chunks if chunk.get("book") in allowed_raw_books]


def read_image_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []

    records = []
    with path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Bad image JSONL at {path}:{line_number}: {exc}") from exc
    return records


def filter_image_records(records: list[dict[str, Any]], allowed_raw_books: set[str]) -> list[dict[str, Any]]:
    if not allowed_raw_books:
        return records
    return [record for record in records if record.get("book") in allowed_raw_books]


def collect_evidence(chunks: list[dict[str, Any]], specs: tuple[ConceptSpec, ...]) -> dict[str, ConceptEvidence]:
    evidence = {spec.slug: ConceptEvidence(spec=spec) for spec in specs}

    for chunk in chunks:
        text = chunk.get("text", "")
        if not text:
            continue
        if likely_non_content_chunk(text, int(chunk.get("page", 0))):
            continue
        for spec in specs:
            score = hit_score(text, int(chunk.get("page", 0)), spec.keywords)
            if score <= 0:
                continue
            keywords = matched_keywords(text, spec.keywords)
            excerpt = make_excerpt(text, spec.keywords)
            hit = ChunkHit(
                id=chunk["id"],
                book=chunk["book"],
                page=int(chunk.get("page", 0)),
                chapter=infer_chapter(text),
                text=text,
                excerpt=excerpt,
                keywords=keywords,
                score=score,
                char_count=int(chunk.get("char_count") or len(text)),
            )
            concept = evidence[spec.slug]
            concept.total_hits += 1
            concept.hit_counts_by_book[hit.book] += 1
            concept.hits_by_book[hit.book].append(hit)

    for concept in evidence.values():
        for book, hits in concept.hits_by_book.items():
            hits.sort(key=lambda item: (-item.score, item.page, item.id))
            concept.hits_by_book[book] = hits[:3]

    return evidence


def selected_hits(concept: ConceptEvidence, max_hits: int = 4) -> list[ChunkHit]:
    candidates = []
    for hits in concept.hits_by_book.values():
        candidates.extend(hits[:1])
    candidates.sort(key=lambda item: (-item.score, item.page, item.book))
    return candidates[:max_hits]


def make_chunk_payload(hit: ChunkHit, book_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    book = book_map[hit.book]
    return {
        "id": hit.id,
        "book": book["id"],
        "bookTitle": book["title"],
        "page": hit.page,
        "chapter": hit.chapter,
        "excerpt": hit.excerpt,
        "keywords": hit.keywords[:5],
    }


def confidence_for(support_books: int, total_books: int, total_hits: int, decision_type: str) -> float:
    coverage = support_books / max(total_books, 1)
    volume = min(math.log10(total_hits + 1) / 3.0, 1.0)
    base = 0.52 + coverage * 0.28 + volume * 0.16
    if decision_type == "keep":
        base -= 0.04
    if decision_type == "remove":
        base = 0.84
    return round(min(max(base, 0.50), 0.96), 2)


def concept_candidate_ids(concept: ConceptEvidence, book_map: dict[str, dict[str, Any]]) -> list[str]:
    ids = []
    for raw_book in sorted(concept.hits_by_book):
        ids.append(f"book-concept-{book_map[raw_book]['id']}-{concept.spec.slug}")
    return ids


def build_active_node(
    concept: ConceptEvidence,
    book_map: dict[str, dict[str, Any]],
    demo_chunks: dict[str, dict[str, Any]],
    total_books: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    hits = selected_hits(concept)
    support_books = sorted(concept.hits_by_book)
    source_chunk_ids = []
    for hit in hits:
        demo_chunks.setdefault(hit.id, make_chunk_payload(hit, book_map))
        source_chunk_ids.append(hit.id)

    book_ids = [book_map[raw]["id"] for raw in support_books]
    book_titles = [book_map[raw]["title"] for raw in support_books]
    pages = [
        {
            "bookId": book_map[hit.book]["id"],
            "bookTitle": book_map[hit.book]["title"],
            "page": hit.page,
        }
        for hit in hits
    ]
    support_count = len(support_books)
    decision_type = concept.spec.decision_type
    status = "merged" if decision_type == "merge" else "kept"
    importance = min(
        0.99,
        concept.spec.base_importance
        + min(support_count / max(total_books, 1), 1.0) * 0.08
        + min(math.log10(concept.total_hits + 1) / 3.0, 1.0) * 0.05,
    )

    node = {
        "id": f"concept-{concept.spec.slug}",
        "label": concept.spec.label,
        "type": "merged_concept" if decision_type == "merge" else "kept_concept",
        "conceptType": concept.spec.node_type,
        "bookIds": book_ids,
        "bookTitles": book_titles,
        "pages": pages,
        "frequency": concept.total_hits,
        "importance": round(importance, 2),
        "excerpt": hits[0].excerpt if hits else "",
        "sourceChunkIds": source_chunk_ids,
        "status": status,
    }

    decision = {
        "id": f"decision-{concept.spec.slug}",
        "type": decision_type,
        "resultNodeId": node["id"],
        "affectedNodeIds": concept_candidate_ids(concept, book_map),
        "sourceBookIds": book_ids,
        "reason": concept.spec.reason_hint
        or f"{concept.spec.label}在{support_count}本教材中重复出现，适合整合为课程图谱节点。",
        "confidence": confidence_for(support_count, total_books, concept.total_hits, decision_type),
        "status": "accepted",
        "feedbackHistory": [
            {
                "by": "demo-teacher",
                "action": "initial_auto_decision",
                "note": "教师可在前端把该决策改为拆分、保留原书视角或移除。",
            }
        ],
    }
    return node, decision


def build_removed_nodes_and_decisions(
    evidence: dict[str, ConceptEvidence],
    book_map: dict[str, dict[str, Any]],
    demo_chunks: dict[str, dict[str, Any]],
    total_books: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    nodes = []
    decisions = []
    for slug, concept in evidence.items():
        hits = selected_hits(concept, max_hits=3)
        if not hits:
            continue
        for hit in hits[:2]:
            demo_chunks.setdefault(hit.id, make_chunk_payload(hit, book_map))
        support_books = sorted(concept.hits_by_book)
        book_ids = [book_map[raw]["id"] for raw in support_books]
        node_id = f"removed-{slug}"
        nodes.append(
            {
                "id": node_id,
                "label": concept.spec.label,
                "type": "removed_candidate",
                "conceptType": concept.spec.node_type,
                "bookIds": book_ids,
                "bookTitles": [book_map[raw]["title"] for raw in support_books],
                "pages": [
                    {
                        "bookId": book_map[hit.book]["id"],
                        "bookTitle": book_map[hit.book]["title"],
                        "page": hit.page,
                    }
                    for hit in hits[:2]
                ],
                "frequency": concept.total_hits,
                "importance": concept.spec.base_importance,
                "excerpt": hits[0].excerpt,
                "sourceChunkIds": [hit.id for hit in hits[:2]],
                "status": "removed",
            }
        )
        decisions.append(
            {
                "id": f"decision-remove-{slug}",
                "type": "remove",
                "resultNodeId": node_id,
                "affectedNodeIds": concept_candidate_ids(concept, book_map),
                "sourceBookIds": book_ids,
                "reason": concept.spec.reason_hint,
                "confidence": confidence_for(len(support_books), total_books, concept.total_hits, "remove"),
                "status": "accepted",
                "feedbackHistory": [
                    {
                        "by": "demo-teacher",
                        "action": "remove_noise",
                        "note": "如教师认为目录或前置信息有教学价值，可恢复为 keep。",
                    }
                ],
            }
        )
    return nodes, decisions


def build_edges(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    active_ids = {node["id"]: node for node in nodes if node["status"] != "removed"}
    edges = []
    for source_slug, target_slug, edge_type, reason in RELATION_HINTS:
        source_id = f"concept-{source_slug}"
        target_id = f"concept-{target_slug}"
        if source_id not in active_ids or target_id not in active_ids:
            continue
        source_books = set(active_ids[source_id]["bookIds"])
        target_books = set(active_ids[target_id]["bookIds"])
        overlap = len(source_books & target_books)
        union = len(source_books | target_books) or 1
        weight = round(0.48 + 0.42 * overlap / union, 2)
        edges.append(
            {
                "source": source_id,
                "target": target_id,
                "type": edge_type,
                "weight": weight,
                "reason": reason,
            }
        )
    return edges


def stable_atomic_id(*parts: object) -> str:
    raw = "|".join(str(part) for part in parts).encode("utf-8", "ignore")
    return hashlib.sha1(raw).hexdigest()[:16]


def split_sentences(text: str) -> list[str]:
    compact = clean_inline(text)
    if not compact:
        return []
    pieces = re.split(r"(?<=[。！？!?；;])|[\n\r]+", compact)
    sentences = []
    for piece in pieces:
        piece = piece.strip(" ，,。；;：:")
        if looks_like_extraction_noise(piece):
            continue
        if 18 <= len(piece) <= 220:
            sentences.append(piece)
        elif len(piece) > 220:
            for start in range(0, len(piece), 140):
                segment = piece[start : start + 180].strip(" ，,。；;：:")
                if len(segment) >= 18:
                    sentences.append(segment)
    return sentences


def looks_like_extraction_noise(text: str) -> bool:
    if not text:
        return True
    visible = re.sub(r"\s+", "", text)
    if not visible:
        return True
    cjk = len(re.findall(r"[\u4e00-\u9fff]", visible))
    latin = len(re.findall(r"[A-Za-z]", visible))
    digits = len(re.findall(r"\d", visible))
    meaningful = cjk + latin + digits
    if meaningful / max(len(visible), 1) < 0.55:
        return True
    if cjk == 0 and latin <= 6 and digits <= 6:
        return True
    return False


def extract_generic_terms(text: str, max_terms: int = 8) -> list[str]:
    terms = []
    for token in TOKEN_RE.findall(text):
        token = token.strip().lower()
        if not token:
            continue
        if len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", token)) / max(len(token), 1) < 0.9:
            continue
        if token in NOISE_MARKERS:
            continue
        if token in GENERIC_STOPWORDS:
            continue
        if len(token) == 2 and token in {"可以", "进行", "由于", "因此", "以及", "或者", "如果"}:
            continue
        terms.append(token)
    counts = Counter(terms)
    return [term for term, _ in counts.most_common(max_terms)]


def build_atomic_knowledge_points(
    chunks: list[dict[str, Any]],
    book_map: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    points: dict[str, dict[str, Any]] = {}
    concept_specs = list(CONCEPTS)
    for chunk in chunks:
        raw_book = chunk.get("book", "")
        if raw_book not in book_map:
            continue
        book = book_map[raw_book]
        text = chunk.get("text", "")
        if not text:
            continue
        if likely_non_content_chunk(text, int(chunk.get("page", 0))):
            continue
        chapter = infer_chapter(text)
        sentences = split_sentences(text)
        for sentence_index, sentence in enumerate(sentences):
            matched_specs = [spec for spec in concept_specs if matched_keywords(sentence, spec.keywords)]
            keywords = sorted(
                {
                    keyword
                    for spec in matched_specs
                    for keyword in matched_keywords(sentence, spec.keywords)
                },
                key=lambda item: (len(item), item),
                reverse=True,
            )
            if not keywords:
                keywords = extract_generic_terms(sentence)
            if not keywords:
                continue
            point_id = "kp-" + stable_atomic_id(
                raw_book,
                chunk.get("page", 0),
                chunk.get("chunk_index", 0),
                sentence_index,
                sentence[:80],
            )
            if point_id in points:
                continue
            points[point_id] = {
                "id": point_id,
                "label": trim_for_label(sentence),
                "type": "knowledge_point",
                "bookId": book["id"],
                "bookTitle": book["title"],
                "page": int(chunk.get("page", 0)),
                "chapter": chapter,
                "sourceChunkId": chunk["id"],
                "excerpt": sentence[:MAX_ATOMIC_EXCERPT_CHARS] + ("..." if len(sentence) > MAX_ATOMIC_EXCERPT_CHARS else ""),
                "keywords": keywords[:8],
                "conceptNodeIds": [f"concept-{spec.slug}" for spec in matched_specs],
            }
    return list(points.values())


def trim_for_label(text: str, max_chars: int = 26) -> str:
    text = clean_inline(text)
    return text if len(text) <= max_chars else text[: max_chars - 1] + "…"


def build_image_figures(
    image_records: list[dict[str, Any]],
    book_map: dict[str, dict[str, Any]],
    knowledge_points: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    points_by_book_page: dict[tuple[str, int], list[str]] = defaultdict(list)
    for point in knowledge_points:
        points_by_book_page[(point["bookTitle"], int(point.get("page", 0)))].append(point["id"])

    figures = []
    for image in image_records:
        raw_book = image.get("book", "")
        if raw_book not in book_map:
            continue
        book = book_map[raw_book]
        page = int(image.get("page", 0))
        near_points = points_by_book_page.get((book["title"], page), [])[:MAX_IMAGE_LINKS_PER_FIGURE]
        figure_id = "fig-" + str(image.get("id") or stable_atomic_id(raw_book, page, image.get("image_index", 0)))
        figures.append(
            {
                "id": figure_id,
                "label": f"{book['title']} p.{page} 图像 {image.get('image_index', 0)}",
                "type": "image_figure",
                "bookId": book["id"],
                "bookTitle": book["title"],
                "page": page,
                "imageIndex": int(image.get("image_index", 0)),
                "name": image.get("name"),
                "format": image.get("format"),
                "width": image.get("width"),
                "height": image.get("height"),
                "byteSize": int(image.get("byte_size") or 0),
                "publicPayload": image.get("public_payload", "metadata_only"),
                "nearKnowledgePointIds": near_points,
            }
        )
    return figures


def build_atomic_edges(
    knowledge_points: list[dict[str, Any]],
    image_figures: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    edges = []
    for point in knowledge_points:
        for concept_id in point.get("conceptNodeIds", []):
            edges.append(
                {
                    "source": point["id"],
                    "target": concept_id,
                    "type": "belongs_to_concept",
                    "reason": "原子知识点命中该概念关键词。",
                }
            )
    for figure in image_figures:
        for point_id in figure.get("nearKnowledgePointIds", []):
            edges.append(
                {
                    "source": figure["id"],
                    "target": point_id,
                    "type": "same_page_evidence",
                    "reason": "图片与知识点位于同一教材页，作为图文教学证据相邻展示。",
                }
            )
    return edges


def build_generic_topic_nodes(
    knowledge_points: list[dict[str, Any]],
    book_map: dict[str, dict[str, Any]],
    demo_chunks: dict[str, dict[str, Any]],
    existing_labels: set[str],
    max_topics: int = 8,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    domain_terms = {keyword for spec in CONCEPTS for keyword in spec.keywords}
    counts = Counter(
        keyword
        for point in knowledge_points
        for keyword in point.get("keywords", [])
        if keyword not in domain_terms and len(keyword) >= 2
    )
    nodes = []
    decisions = []
    for term, count in counts.most_common(max_topics * 3):
        if len(nodes) >= max_topics:
            break
        if term in existing_labels:
            continue
        points = [point for point in knowledge_points if term in point.get("keywords", [])]
        if len(points) < 3:
            continue
        by_book: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for point in points:
            by_book[point["bookTitle"]].append(point)
        selected_points = [items[0] for _, items in sorted(by_book.items())][:4]
        book_titles = sorted(by_book)
        book_ids = []
        for title in book_titles:
            raw = next((raw for raw, book in book_map.items() if book["title"] == title), "")
            if raw:
                book_ids.append(book_map[raw]["id"])
        source_chunk_ids = []
        for point in selected_points:
            source_chunk_ids.append(point["sourceChunkId"])
            if point["sourceChunkId"] not in demo_chunks:
                demo_chunks[point["sourceChunkId"]] = {
                    "id": point["sourceChunkId"],
                    "book": point["bookId"],
                    "bookTitle": point["bookTitle"],
                    "page": point["page"],
                    "chapter": point["chapter"],
                    "excerpt": point["excerpt"],
                    "keywords": point.get("keywords", [])[:5],
                }
        node_id = "topic-" + stable_atomic_id(term)
        decision_type = "merge" if len(book_titles) > 1 else "keep"
        nodes.append(
            {
                "id": node_id,
                "label": term,
                "type": "generic_topic",
                "conceptType": "generic_topic",
                "bookIds": book_ids,
                "bookTitles": book_titles,
                "pages": [
                    {"bookId": point["bookId"], "bookTitle": point["bookTitle"], "page": point["page"]}
                    for point in selected_points
                ],
                "frequency": count,
                "importance": round(min(0.88, 0.56 + math.log10(count + 1) / 5), 2),
                "excerpt": selected_points[0]["excerpt"],
                "sourceChunkIds": source_chunk_ids,
                "status": "merged" if decision_type == "merge" else "kept",
            }
        )
        decisions.append(
            {
                "id": f"decision-topic-{stable_atomic_id(term)}",
                "type": decision_type,
                "resultNodeId": node_id,
                "affectedNodeIds": [f"atomic-topic-{point['id']}" for point in selected_points],
                "sourceBookIds": book_ids,
                "reason": f"通用教材主题“{term}”在原子知识点中高频出现，系统自动聚合为可教学主题节点。",
                "confidence": round(min(0.9, 0.58 + math.log10(count + 1) / 6), 2),
                "status": "accepted",
                "feedbackHistory": [
                    {
                        "by": "demo-teacher",
                        "action": "generic_topic_cluster",
                        "note": "该节点来自通用关键词聚合，不依赖医学固定词表。",
                    }
                ],
            }
        )
    return nodes, decisions


def top_concepts(evidence: dict[str, ConceptEvidence], limit: int = 20) -> list[ConceptEvidence]:
    concepts = [concept for concept in evidence.values() if concept.total_hits > 0]
    concepts.sort(
        key=lambda item: (
            item.spec.decision_type != "merge",
            -item.spec.base_importance,
            -len(item.hits_by_book),
            -item.total_hits,
            item.spec.slug,
        )
    )
    merge = [concept for concept in concepts if concept.spec.decision_type == "merge"]
    keep = [concept for concept in concepts if concept.spec.decision_type == "keep"]
    selected = merge[:15] + keep[:5]
    return selected[:limit]


def build_report(
    nodes: list[dict[str, Any]],
    decisions: list[dict[str, Any]],
    stats: dict[str, Any],
    chunk_payloads: list[dict[str, Any]],
    atomic_stats: dict[str, Any],
    selected_book_titles: list[str],
) -> dict[str, Any]:
    active = [node for node in nodes if node["status"] != "removed"]
    removed = [node for node in nodes if node["status"] == "removed"]
    merge_count = sum(1 for decision in decisions if decision["type"] == "merge")
    keep_count = sum(1 for decision in decisions if decision["type"] == "keep")
    remove_count = sum(1 for decision in decisions if decision["type"] == "remove")

    def citation_for(keyword: str) -> dict[str, Any] | None:
        for chunk in chunk_payloads:
            if keyword in chunk.get("keywords", []) or keyword in chunk.get("excerpt", ""):
                return {
                    "bookTitle": chunk["bookTitle"],
                    "page": chunk["page"],
                    "excerpt": chunk["excerpt"],
                }
        return None

    cases = []
    for label, focus in (("炎症", "跨书合并"), ("休克", "机制链"), ("病毒性肝炎", "专题保留")):
        node = next((item for item in active if item["label"] == label), None)
        if not node:
            continue
        citation = citation_for(label) or citation_for(node["label"][:2])
        cases.append(
            {
                "title": f"{label}: {focus}",
                "decision": node["status"],
                "nodeId": node["id"],
                "teachingUse": "用于课堂上追问不同教材的定义、机制、疾病场景和页码证据。",
                "citation": citation,
            }
        )

    return {
        "summary": (
            "PointPoint 是可输入任意教材并生成知识图谱的通用产品；"
            f"当前首版测试案例只使用 {'、'.join(selected_book_titles)}。"
        ),
        "bullets": [
            f"当前案例教材 {len(selected_book_titles)} 本：{'、'.join(selected_book_titles)}。",
            f"原始单书候选节点 {stats['original_nodes']} 个，集成后有效节点 {stats['integrated_nodes']} 个，图谱压缩比 {stats['graph_compression_ratio']:.2f}。",
            f"自动决策包含 merge {merge_count} 条、keep {keep_count} 条、remove {remove_count} 条，教师反馈入口保留在 feedbackHistory。",
            f"原子层包含知识点 {atomic_stats['knowledge_points']} 条、图片节点 {atomic_stats['image_figures']} 个，图片默认只公开 metadata。",
            f"RAG 只暴露 {len(chunk_payloads)} 条短摘录，避免把完整教材正文复制进前端数据包。",
            f"内容摘录压缩比 {stats['content_compression_ratio']:.4f}，低于目标 {stats['target_ratio']:.2f}。",
        ],
        "cases": cases,
        "teaching_integrity": [
            "merge 只合并同主题教学节点，不删除来源书名、页码和短摘录。",
            "keep 保留高价值单书视角，适合教师强调结构、发育或具体疾病专题。",
            "remove 仅移除出版元数据、扫码提示、目录索引等低教学价值候选项。",
            "所有自动决策都带 confidence 和 feedbackHistory，前端可让教师改写决策状态。",
        ],
    }


def build_payload(
    chunks_path: Path,
    manifest_path: Path,
    images_path: Path,
    include_books: list[str] | None = None,
) -> dict[str, Any]:
    include_books = include_books or []
    manifest = load_manifest(manifest_path)
    books, book_map = load_books(manifest)
    books, book_map = filter_books(books, book_map, include_books)
    allowed_raw_books = set(book_map)
    chunks = filter_chunks(read_chunks(chunks_path), allowed_raw_books)
    image_records = filter_image_records(read_image_records(images_path), allowed_raw_books)
    total_source_chars = sum(int(chunk.get("char_count") or len(chunk.get("text", ""))) for chunk in chunks)

    concept_evidence = collect_evidence(chunks, CONCEPTS)
    remove_evidence = collect_evidence(chunks, REMOVE_SPECS)

    demo_chunks: dict[str, dict[str, Any]] = {}
    active_nodes = []
    decisions = []
    selected_concepts = top_concepts(concept_evidence)

    for concept in selected_concepts:
        node, decision = build_active_node(concept, book_map, demo_chunks, len(books))
        active_nodes.append(node)
        decisions.append(decision)

    removed_nodes, remove_decisions = build_removed_nodes_and_decisions(
        remove_evidence, book_map, demo_chunks, len(books)
    )
    nodes = active_nodes + removed_nodes
    decisions.extend(remove_decisions)

    knowledge_points = build_atomic_knowledge_points(chunks, book_map)
    image_figures = build_image_figures(image_records, book_map, knowledge_points)
    atomic_edges = build_atomic_edges(knowledge_points, image_figures)
    generic_nodes, generic_decisions = build_generic_topic_nodes(
        knowledge_points,
        book_map,
        demo_chunks,
        {node["label"] for node in nodes},
        max_topics=8,
    )
    nodes.extend(generic_nodes)
    decisions.extend(generic_decisions)
    graph_edges = build_edges(nodes)

    original_nodes = sum(len(concept.hits_by_book) for concept in concept_evidence.values())
    original_nodes += sum(len(concept.hits_by_book) for concept in remove_evidence.values())
    original_nodes = max(original_nodes, len(knowledge_points) + len(image_figures))
    integrated_nodes = len([node for node in nodes if node.get("status") != "removed"])
    graph_ratio = integrated_nodes / max(original_nodes, 1)

    required_ids = []
    for node in nodes:
        if node.get("sourceChunkIds"):
            required_ids.append(node["sourceChunkIds"][0])

    ordered_ids = []
    for chunk_id in required_ids + list(demo_chunks):
        if chunk_id in demo_chunks and chunk_id not in ordered_ids:
            ordered_ids.append(chunk_id)
        if len(ordered_ids) >= MAX_DEMO_CHUNKS:
            break

    chunk_payloads = [demo_chunks[chunk_id] for chunk_id in ordered_ids]
    if len(demo_chunks) > MAX_DEMO_CHUNKS:
        keep_ids = {chunk["id"] for chunk in chunk_payloads}
        for node in nodes:
            node["sourceChunkIds"] = [chunk_id for chunk_id in node["sourceChunkIds"] if chunk_id in keep_ids]

    excerpt_chars = sum(len(chunk.get("excerpt", "")) for chunk in chunk_payloads)
    content_ratio = excerpt_chars / max(total_source_chars, 1)
    stats = {
        "original_nodes": original_nodes,
        "integrated_nodes": integrated_nodes,
        "graph_compression_ratio": round(graph_ratio, 4),
        "content_compression_ratio": round(content_ratio, 4),
        "target_ratio": TARGET_RATIO,
        "target_met": graph_ratio <= TARGET_RATIO and content_ratio <= TARGET_RATIO,
        "warnings": [],
    }
    atomic_stats = {
        "knowledge_points": len(knowledge_points),
        "image_figures": len(image_figures),
        "atomic_edges": len(atomic_edges),
        "image_payload_policy": "metadata_only",
        "image_inventory_source": str(images_path) if image_records else None,
    }

    if graph_ratio > TARGET_RATIO:
        stats["warnings"].append(
            f"Graph compression ratio {graph_ratio:.4f} exceeds target {TARGET_RATIO:.2f}; "
            "teacher review or stricter clustering should reduce the integrated view."
        )
    if content_ratio > TARGET_RATIO:
        stats["warnings"].append(
            f"Content compression ratio {content_ratio:.4f} exceeds target {TARGET_RATIO:.2f}; "
            "shorten excerpts or chunk count before final publication."
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "product": {
            "name": "PointPoint",
            "positioning": "可以输入任意教材并自动生成知识图谱的通用产品。",
            "domainAgnostic": True,
            "currentTestCaseOnly": True,
        },
        "inputScope": {
            "mode": "filtered_case" if include_books else "all_available_books",
            "includeBooks": include_books,
            "selectedBooks": [book["title"] for book in books],
            "sourceDirectory": "textbooks/",
        },
        "testCase": {
            "name": "局部解剖学 + 病理学首版案例",
            "purpose": "用两本结构差异明显的教材验证通用解析、原子知识点、图片节点、图谱聚合和可追溯引用链路。",
            "books": [book["title"] for book in books],
        },
        "granularity": {
            "defaultGraphLayer": "integrated",
            "atomicGraphLayer": "atomic",
            "knowledgePointRule": "每个可教学句段生成一个 knowledge_point 节点；若命中领域词表则挂到领域概念，否则进入通用 topic 聚合。",
            "imageRule": "每个 pypdf 可枚举的 PDF image object 生成一个 image_figure 节点；公开 payload 默认 metadata only。",
            "publicCopyrightBoundary": "不默认导出或公开教材原图和完整教材正文。",
        },
        "compression_method": (
            "keyword-grounded textbook concept extraction -> per-book candidate nodes -> "
            "cross-book merge/keep/remove decisions; only short citation excerpts are exported"
        ),
        "books": books,
        "chunks": chunk_payloads,
        "graph": {
            "nodes": nodes,
            "edges": graph_edges,
            "layers": {
                "integrated": {"nodes": len(nodes), "edges": len(graph_edges)},
                "atomic": {
                    "knowledgePoints": len(knowledge_points),
                    "imageFigures": len(image_figures),
                    "edges": len(atomic_edges),
                },
            },
        },
        "atomic": {
            "stats": atomic_stats,
            "knowledgePoints": knowledge_points,
            "imageFigures": image_figures,
            "edges": atomic_edges,
        },
        "integration": {
            "stats": stats,
            "decisions": decisions,
        },
        "rag": {
            "suggestedQuestions": [
                "局部解剖学和病理学在结构位置与病变机制上如何互补？",
                "炎症在病理学中有哪些原文证据？",
                "解剖定位相关知识点有哪些？请给出页码证据。",
                "哪些节点被自动移除？教师是否应该恢复其中某些内容？",
                "当前案例中有哪些图片节点和同页知识点相邻？",
            ]
        },
        "report": build_report(
            nodes,
            decisions,
            stats,
            chunk_payloads,
            atomic_stats,
            [book["title"] for book in books],
        ),
    }
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Build PointPoint demo JSON from local textbook chunks.")
    parser.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--images", type=Path, default=DEFAULT_IMAGES)
    parser.add_argument(
        "--include-books",
        default="",
        help="Comma-separated book title filters for the current test case, e.g. 局部解剖学,病理学.",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    payload = build_payload(args.chunks, args.manifest, args.images, parse_include_books(args.include_books))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    stats = payload["integration"]["stats"]
    print(f"[done] wrote {args.out}")
    print(
        "[stats] "
        f"books={len(payload['books'])} chunks={len(payload['chunks'])} "
        f"nodes={len(payload['graph']['nodes'])} active={stats['integrated_nodes']} "
        f"knowledge_points={payload['atomic']['stats']['knowledge_points']} "
        f"image_figures={payload['atomic']['stats']['image_figures']} "
        f"decisions={len(payload['integration']['decisions'])} "
        f"graph_ratio={stats['graph_compression_ratio']:.4f} "
        f"content_ratio={stats['content_compression_ratio']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
