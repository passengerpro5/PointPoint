"""Lightweight canonical content contracts for PointPoint runtime artifacts.

The first-stage contract is intentionally dependency-free: dataclasses describe
the shape, while dict validators keep JSONL artifacts checkable from scripts,
tests, or FastAPI code without requiring a database or object store.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Literal


SCHEMA_VERSION = "pointpoint-canonical-content/v0.1"
ARTIFACT_TYPE = "canonical_content_jsonl"

RecordKind = Literal[
    "artifact_version",
    "source_manifest",
    "page_element",
    "canonical_chunk",
    "claim",
    "atomic_knowledge_point",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stable_id(*parts: Any, prefix: str = "") -> str:
    raw = "|".join(str(part) for part in parts).encode("utf-8", "ignore")
    digest = hashlib.sha1(raw).hexdigest()[:16]
    return f"{prefix}{digest}" if prefix else digest


def content_sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", "ignore")).hexdigest()


def public_dict(value: Any) -> dict[str, Any]:
    payload = asdict(value)
    return {key: item for key, item in payload.items() if item is not None}


@dataclass(frozen=True)
class SourceManifest:
    kind: RecordKind
    source_id: str
    title: str
    file_path: str
    source_type: str = "pdf"
    pages: int = 0
    processed_pages: int = 0
    extracted_pages: int = 0
    empty_pages: int = 0
    chunks: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class CanonicalPageElement:
    kind: RecordKind
    element_id: str
    source_id: str
    source_title: str
    chapter: str
    page: int
    element_type: str
    text: str
    chunk_ids: list[str]
    provenance: dict[str, Any]
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class Claim:
    kind: RecordKind
    claim_id: str
    source_id: str
    source_title: str
    chapter: str
    page: int
    chunk_id: str
    text: str
    confidence: float
    provenance: dict[str, Any]
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class AtomicKnowledgePoint:
    kind: RecordKind
    knowledge_point_id: str
    source_id: str
    source_title: str
    chapter: str
    page: int
    chunk_id: str
    label: str
    summary: str
    evidence_text: str
    confidence: float
    provenance: dict[str, Any]
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class CanonicalChunk:
    kind: RecordKind
    chunk_id: str
    source_id: str
    source_title: str
    chapter: str
    page: int
    chunk_index: int
    text: str
    char_count: int
    content_sha1: str
    element_ids: list[str]
    claim_ids: list[str]
    knowledge_point_ids: list[str]
    provenance: dict[str, Any]
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class ArtifactVersion:
    kind: RecordKind
    artifact_id: str
    artifact_type: str
    version: str
    schema_version: str
    created_at: str
    source_manifest_path: str
    chunks_path: str
    output_path: str
    source_hashes: dict[str, str]
    record_count: int
    counts: dict[str, int]
    immutable: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "artifact_version": (
        "kind",
        "artifact_id",
        "artifact_type",
        "version",
        "schema_version",
        "created_at",
        "source_manifest_path",
        "chunks_path",
        "output_path",
        "source_hashes",
        "record_count",
        "counts",
    ),
    "source_manifest": ("kind", "source_id", "title", "file_path", "schema_version"),
    "page_element": (
        "kind",
        "element_id",
        "source_id",
        "source_title",
        "chapter",
        "page",
        "element_type",
        "text",
        "chunk_ids",
        "provenance",
        "schema_version",
    ),
    "canonical_chunk": (
        "kind",
        "chunk_id",
        "source_id",
        "source_title",
        "chapter",
        "page",
        "chunk_index",
        "text",
        "char_count",
        "content_sha1",
        "element_ids",
        "claim_ids",
        "knowledge_point_ids",
        "provenance",
        "schema_version",
    ),
    "claim": (
        "kind",
        "claim_id",
        "source_id",
        "source_title",
        "chapter",
        "page",
        "chunk_id",
        "text",
        "confidence",
        "provenance",
        "schema_version",
    ),
    "atomic_knowledge_point": (
        "kind",
        "knowledge_point_id",
        "source_id",
        "source_title",
        "chapter",
        "page",
        "chunk_id",
        "label",
        "summary",
        "evidence_text",
        "confidence",
        "provenance",
        "schema_version",
    ),
}


def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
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
            yield payload


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        for record in records:
            out.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def validate_record(record: dict[str, Any], line_number: int | None = None) -> list[str]:
    prefix = f"line {line_number}: " if line_number else ""
    errors: list[str] = []
    kind = record.get("kind")
    if kind not in REQUIRED_FIELDS:
        return [f"{prefix}unknown kind: {kind!r}"]
    for field_name in REQUIRED_FIELDS[kind]:
        if field_name not in record:
            errors.append(f"{prefix}{kind} missing {field_name}")
    if record.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"{prefix}{kind} has unsupported schema_version={record.get('schema_version')!r}")
    for int_field in ("page", "chunk_index", "char_count", "record_count"):
        if int_field in record and not isinstance(record[int_field], int):
            errors.append(f"{prefix}{kind}.{int_field} must be int")
    if "page" in record and isinstance(record["page"], int) and record["page"] < 0:
        errors.append(f"{prefix}{kind}.page must be non-negative")
    for list_field in ("chunk_ids", "element_ids", "claim_ids", "knowledge_point_ids"):
        if list_field in record and not isinstance(record[list_field], list):
            errors.append(f"{prefix}{kind}.{list_field} must be list")
    if "provenance" in record and not isinstance(record["provenance"], dict):
        errors.append(f"{prefix}{kind}.provenance must be object")
    if kind == "canonical_chunk":
        text = record.get("text")
        if isinstance(text, str):
            expected = content_sha1(text)
            if record.get("content_sha1") != expected:
                errors.append(f"{prefix}canonical_chunk.content_sha1 mismatch")
        if record.get("char_count") != len(text or ""):
            errors.append(f"{prefix}canonical_chunk.char_count mismatch")
        provenance = record.get("provenance") or {}
        for field_name in ("source", "chapter", "page", "chunk"):
            if field_name not in provenance:
                errors.append(f"{prefix}canonical_chunk.provenance missing {field_name}")
    return errors


def validate_records(records: Iterable[dict[str, Any]], max_errors: int = 50) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    errors: list[str] = []
    artifact_versions = 0
    for line_number, record in enumerate(records, start=1):
        kind = str(record.get("kind"))
        counts[kind] += 1
        if kind == "artifact_version":
            artifact_versions += 1
        record_errors = validate_record(record, line_number)
        errors.extend(record_errors)
        if len(errors) >= max_errors:
            break
    if artifact_versions != 1:
        errors.append(f"expected exactly one artifact_version record, got {artifact_versions}")
    return {"ok": not errors, "counts": dict(sorted(counts.items())), "errors": errors[:max_errors]}


def validate_jsonl(path: Path, max_errors: int = 50) -> dict[str, Any]:
    return validate_records(iter_jsonl(path), max_errors=max_errors)


def file_sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
