"""Application service layer for projects, tasks, graph payloads, and feedback."""

from __future__ import annotations

import json
import re
import shutil
import threading
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator
from xml.etree import ElementTree

from fastapi import HTTPException, UploadFile

from scripts.build_retrieval_index import build_retrieval_index
from scripts.build_pointpoint_demo import build_payload, parse_include_books
from scripts.extract_textbook_chunks import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    chunk_text,
    extract_textbook_file,
    normalize_text,
    stable_id as chunk_stable_id,
)
from scripts.extract_textbook_images import extract_pdf_images

from .config import settings
from .db import connect, row_to_dict
from .rag import answer_lui_question, answer_question
from .summary_tree import build_summary_tree, write_summary_tree
from .vision import analyze_image_with_codex_local


DEFAULT_PROJECT_ID = "default"
SAFE_UPLOAD_EXTENSIONS = {".pdf", ".txt", ".md", ".docx", ".csv", ".xlsx", ".xls"}
PARTIAL_UPLOADS_DIRNAME = ".partial_uploads"
UPLOAD_ID_PATTERN = re.compile(r"^up-[a-f0-9]{12}$")
MIN_UPLOAD_CHUNK_BYTES = 1024 * 1024


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Artifact not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"Bad artifact JSON: {path}") from exc


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def artifact_path(project_id: str) -> Path:
    return settings.artifact_dir / project_id / "pointpoint_demo.json"


def parse_json_field(value: str | None, default: Any) -> Any:
    try:
        return json.loads(value or "")
    except json.JSONDecodeError:
        return default


def record_project_artifact(
    project_id: str,
    artifact_type: str,
    path: Path | str,
    *,
    status: str = "ready",
    summary: dict[str, Any] | None = None,
    task_id: str | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    artifact_id = "art-" + uuid.uuid4().hex[:12]
    timestamp = timestamp or now_iso()
    path_text = str(path)
    summary_json = json.dumps(summary or {}, ensure_ascii=False, sort_keys=True)
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO project_artifacts(id, project_id, task_id, artifact_type, path, status, summary_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(project_id, artifact_type, path) DO UPDATE SET
              task_id = excluded.task_id,
              status = excluded.status,
              summary_json = excluded.summary_json,
              updated_at = excluded.updated_at
            """,
            (artifact_id, project_id, task_id, artifact_type, path_text, status, summary_json, timestamp, timestamp),
        )
        row = conn.execute(
            """
            SELECT * FROM project_artifacts
            WHERE project_id = ? AND artifact_type = ? AND path = ?
            """,
            (project_id, artifact_type, path_text),
        ).fetchone()
    item = dict(row)
    item["summary"] = parse_json_field(item.pop("summary_json", "{}"), {})
    return item


def list_project_artifacts(project_id: str, owner_id: str = "demo") -> list[dict[str, Any]]:
    get_project_row(project_id, owner_id)
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM project_artifacts
            WHERE project_id = ?
            ORDER BY updated_at DESC, artifact_type ASC
            """,
            (project_id,),
        ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["summary"] = parse_json_field(item.pop("summary_json", "{}"), {})
        items.append(item)
    return items


def payload_summary_from_payload(payload: dict[str, Any]) -> dict[str, Any]:
    stats = payload.get("integration", {}).get("stats", {})
    atomic_stats = payload.get("atomic", {}).get("stats", {})
    return {
        "generated_at": payload.get("generated_at"),
        "books": payload.get("books", []),
        "graph": {
            "nodes": len(payload.get("graph", {}).get("nodes", [])),
            "edges": len(payload.get("graph", {}).get("edges", [])),
        },
        "decisions": len(payload.get("integration", {}).get("decisions", [])),
        "stats": stats,
        "atomic": atomic_stats,
    }


def ensure_default_project() -> None:
    settings.runtime_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.artifact_dir.mkdir(parents=True, exist_ok=True)
    path = None
    if settings.default_payload_path.exists():
        path = artifact_path(DEFAULT_PROJECT_ID)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(settings.default_payload_path, path)
    timestamp = now_iso()
    with connect() as conn:
        exists = conn.execute("SELECT * FROM projects WHERE id = ?", (DEFAULT_PROJECT_ID,)).fetchone()
        if exists:
            if exists["owner_id"] != "public":
                conn.execute("UPDATE projects SET owner_id = ?, updated_at = ? WHERE id = ?", ("public", timestamp, DEFAULT_PROJECT_ID))
            if path and Path(exists["payload_path"] or "") != path:
                conn.execute(
                    "UPDATE projects SET payload_path = ?, updated_at = ? WHERE id = ?",
                    (str(path), timestamp, DEFAULT_PROJECT_ID),
                )
        else:
            conn.execute(
                """
                INSERT INTO projects(id, owner_id, name, description, payload_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    DEFAULT_PROJECT_ID,
                    "public",
                    "PointPoint two-book demo",
                    "Default public demo project backed by a runtime copy of the synthetic public payload.",
                    str(path) if path else None,
                    timestamp,
                    timestamp,
                ),
            )
    if path:
        payload = load_json(path)
        record_project_artifact(
            DEFAULT_PROJECT_ID,
            "graph_payload",
            path,
            summary=payload_summary_from_payload(payload),
            timestamp=timestamp,
        )


def create_project(name: str, description: str = "", owner_id: str = "demo") -> dict[str, Any]:
    project_id = "proj-" + uuid.uuid4().hex[:12]
    timestamp = now_iso()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO projects(id, owner_id, name, description, payload_path, created_at, updated_at)
            VALUES (?, ?, ?, ?, NULL, ?, ?)
            """,
            (project_id, owner_id, name, description, timestamp, timestamp),
        )
    return get_project(project_id, owner_id)


def list_projects(owner_id: str = "demo") -> list[dict[str, Any]]:
    ensure_default_project()
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM projects WHERE owner_id IN (?, 'public') ORDER BY updated_at DESC",
            (owner_id,),
        ).fetchall()
    return [summarize_project(dict(row)) for row in rows]


def get_project_row(project_id: str, owner_id: str | None = None, write: bool = False) -> dict[str, Any]:
    ensure_default_project()
    with connect() as conn:
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    project = row_to_dict(row)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if owner_id and project.get("owner_id") not in {owner_id, "public"}:
        raise HTTPException(status_code=404, detail="Project not found")
    if write and project.get("owner_id") == "public":
        raise HTTPException(status_code=403, detail="Public demo project is read-only; create a project first")
    return project


def get_project(project_id: str, owner_id: str = "demo") -> dict[str, Any]:
    return summarize_project(get_project_row(project_id, owner_id), include_payload_summary=True)


def payload_for_project(project_id: str, owner_id: str = "demo") -> tuple[dict[str, Any], Path]:
    project = get_project_row(project_id, owner_id)
    if not project.get("payload_path"):
        raise HTTPException(status_code=404, detail="Project has no graph artifact yet")
    path = Path(project["payload_path"])
    return load_json(path), path


def summarize_project(project: dict[str, Any], include_payload_summary: bool = False) -> dict[str, Any]:
    payload_summary: dict[str, Any] = {}
    if project.get("payload_path") and Path(project["payload_path"]).exists():
        payload = load_json(Path(project["payload_path"]))
        stats = payload.get("integration", {}).get("stats", {})
        atomic_stats = payload.get("atomic", {}).get("stats", {})
        payload_summary = {
            "generated_at": payload.get("generated_at"),
            "books": payload.get("books", []),
            "graph": {
                "nodes": len(payload.get("graph", {}).get("nodes", [])),
                "edges": len(payload.get("graph", {}).get("edges", [])),
            },
            "decisions": len(payload.get("integration", {}).get("decisions", [])),
            "stats": stats,
            "atomic": atomic_stats,
        }
    base = {
        "id": project["id"],
        "owner_id": project.get("owner_id", "demo"),
        "name": project["name"],
        "description": project.get("description", ""),
        "has_graph": bool(project.get("payload_path")),
        "created_at": project["created_at"],
        "updated_at": project["updated_at"],
    }
    if include_payload_summary or payload_summary:
        base["payload"] = payload_summary
    return base


def sanitize_filename(filename: str) -> str:
    name = Path(filename or "upload.bin").name
    name = re.sub(r"[^A-Za-z0-9._\-\u4e00-\u9fff]+", "_", name).strip("._")
    return name or f"upload-{uuid.uuid4().hex[:8]}"


def format_byte_size(value: int | None) -> str:
    if value is None:
        return "unknown size"
    units = (("GiB", 1024**3), ("MiB", 1024**2), ("KiB", 1024), ("B", 1))
    for suffix, factor in units:
        if value >= factor or suffix == "B":
            amount = value / factor
            return f"{amount:.2f} {suffix}" if factor != 1 else f"{value} B"
    return f"{value} B"


def upload_limit_error(*, observed_bytes: int | None = None, content_length: int | None = None) -> HTTPException:
    details = [
        "Uploaded file exceeds configured limit "
        f"({format_byte_size(settings.max_upload_bytes)} / {settings.max_upload_bytes} bytes)."
    ]
    if observed_bytes is not None:
        details.append(f"Observed upload size: {format_byte_size(observed_bytes)} / {observed_bytes} bytes.")
    if content_length is not None:
        details.append(f"Request Content-Length: {format_byte_size(content_length)} / {content_length} bytes.")
    details.append("Set POINTPOINT_MAX_UPLOAD_BYTES higher only if the deployment proxy and storage also allow it.")
    return HTTPException(
        status_code=413,
        detail=" ".join(details),
    )


def validate_upload_filename(filename: str) -> str:
    safe_name = sanitize_filename(filename)
    suffix = Path(safe_name).suffix.lower()
    if suffix not in SAFE_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file extension: {suffix or '(none)'}")
    return safe_name


def ensure_upload_size_allowed(byte_size: int | None) -> None:
    if byte_size is not None and byte_size > settings.max_upload_bytes:
        raise upload_limit_error(observed_bytes=byte_size)


def project_upload_dir(project_id: str) -> Path:
    path = settings.upload_dir / project_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def partial_upload_dir(project_id: str, upload_id: str) -> Path:
    if not UPLOAD_ID_PATTERN.match(upload_id):
        raise HTTPException(status_code=404, detail="Chunked upload session not found")
    return project_upload_dir(project_id) / PARTIAL_UPLOADS_DIRNAME / upload_id


def configured_part_size(requested_part_size: int | None = None) -> int:
    configured = max(MIN_UPLOAD_CHUNK_BYTES, min(settings.upload_chunk_bytes, settings.max_upload_bytes))
    if not requested_part_size:
        return configured
    return max(MIN_UPLOAD_CHUNK_BYTES, min(int(requested_part_size), configured))


def record_textbook_upload(
    project_id: str,
    textbook_id: str,
    filename: str,
    destination: Path,
    content_type: str | None,
    byte_size: int,
    *,
    upload_mode: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    timestamp = now_iso()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO textbooks(id, project_id, filename, storage_path, content_type, byte_size, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                textbook_id,
                project_id,
                filename,
                str(destination),
                content_type or "",
                byte_size,
                "uploaded",
                timestamp,
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (timestamp, project_id))
    return {
        "id": textbook_id,
        "project_id": project_id,
        "filename": filename,
        "format": Path(filename).suffix.lower().lstrip(".") or "unknown",
        "byte_size": byte_size,
        "content_type": content_type or "",
        "status": "uploaded",
        "stored_locally": True,
        "public_payload": "metadata_only",
        "upload_mode": upload_mode,
        "max_upload_bytes": settings.max_upload_bytes,
        **(extra or {}),
    }


def upload_textbook(project_id: str, file: UploadFile, owner_id: str = "demo", request_content_length: int | None = None) -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    filename = validate_upload_filename(file.filename or "")
    if request_content_length and request_content_length > settings.max_upload_bytes + settings.upload_preflight_overhead_bytes:
        raise upload_limit_error(content_length=request_content_length)
    textbook_id = "tb-" + uuid.uuid4().hex[:12]
    project_dir = project_upload_dir(project_id)
    destination = project_dir / f"{textbook_id}-{filename}"
    bytes_written = 0
    try:
        with destination.open("wb") as out:
            while True:
                chunk = file.file.read(configured_part_size())
                if not chunk:
                    break
                bytes_written += len(chunk)
                if bytes_written > settings.max_upload_bytes:
                    raise upload_limit_error(observed_bytes=bytes_written)
                out.write(chunk)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return record_textbook_upload(project_id, textbook_id, filename, destination, file.content_type, bytes_written, upload_mode="multipart")


async def upload_textbook_stream(
    project_id: str,
    filename: str,
    content_type: str | None,
    chunks: AsyncIterator[bytes],
    owner_id: str = "demo",
    declared_size: int | None = None,
) -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    filename = validate_upload_filename(filename)
    ensure_upload_size_allowed(declared_size)
    textbook_id = "tb-" + uuid.uuid4().hex[:12]
    destination = project_upload_dir(project_id) / f"{textbook_id}-{filename}"
    bytes_written = 0
    try:
        with destination.open("wb") as out:
            async for chunk in chunks:
                if not chunk:
                    continue
                bytes_written += len(chunk)
                if bytes_written > settings.max_upload_bytes:
                    raise upload_limit_error(observed_bytes=bytes_written)
                out.write(chunk)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return record_textbook_upload(
        project_id,
        textbook_id,
        filename,
        destination,
        content_type,
        bytes_written,
        upload_mode="raw",
    )


def init_chunked_upload(
    project_id: str,
    filename: str,
    byte_size: int,
    content_type: str | None = "",
    owner_id: str = "demo",
    part_size: int | None = None,
) -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    filename = validate_upload_filename(filename)
    if byte_size < 0:
        raise HTTPException(status_code=400, detail="byte_size must be non-negative")
    ensure_upload_size_allowed(byte_size)
    upload_id = "up-" + uuid.uuid4().hex[:12]
    textbook_id = "tb-" + uuid.uuid4().hex[:12]
    part_bytes = configured_part_size(part_size)
    total_parts = (byte_size + part_bytes - 1) // part_bytes if byte_size else 1
    session_dir = partial_upload_dir(project_id, upload_id)
    session_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "upload_id": upload_id,
        "project_id": project_id,
        "textbook_id": textbook_id,
        "filename": filename,
        "content_type": content_type or "",
        "byte_size": byte_size,
        "part_size": part_bytes,
        "total_parts": total_parts,
        "created_at": now_iso(),
    }
    write_json(session_dir / "manifest.json", manifest)
    return {
        "upload_id": upload_id,
        "project_id": project_id,
        "filename": filename,
        "format": Path(filename).suffix.lower().lstrip(".") or "unknown",
        "byte_size": byte_size,
        "part_size": part_bytes,
        "total_parts": total_parts,
        "max_upload_bytes": settings.max_upload_bytes,
    }


def load_chunked_manifest(project_id: str, upload_id: str) -> dict[str, Any]:
    session_dir = partial_upload_dir(project_id, upload_id)
    manifest_path = session_dir / "manifest.json"
    if not manifest_path.exists():
        raise HTTPException(status_code=404, detail="Chunked upload session not found")
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail="Chunked upload manifest is corrupted") from exc


async def upload_textbook_chunk(
    project_id: str,
    upload_id: str,
    part_index: int,
    chunks: AsyncIterator[bytes],
    owner_id: str = "demo",
    declared_size: int | None = None,
) -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    manifest = load_chunked_manifest(project_id, upload_id)
    total_parts = int(manifest.get("total_parts") or 0)
    part_size = int(manifest.get("part_size") or configured_part_size())
    if part_index < 0 or part_index >= total_parts:
        raise HTTPException(status_code=400, detail="part_index is outside this upload session")
    if declared_size is not None and declared_size > part_size:
        raise HTTPException(status_code=413, detail=f"Upload chunk exceeds part limit ({format_byte_size(part_size)})")

    session_dir = partial_upload_dir(project_id, upload_id)
    part_path = session_dir / f"part-{part_index:06d}"
    tmp_path = part_path.with_suffix(".tmp")
    bytes_written = 0
    try:
        with tmp_path.open("wb") as out:
            async for chunk in chunks:
                if not chunk:
                    continue
                bytes_written += len(chunk)
                if bytes_written > part_size:
                    raise HTTPException(status_code=413, detail=f"Upload chunk exceeds part limit ({format_byte_size(part_size)})")
                out.write(chunk)
        tmp_path.replace(part_path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    received = len(list(session_dir.glob("part-*")))
    return {
        "upload_id": upload_id,
        "part_index": part_index,
        "byte_size": bytes_written,
        "received_parts": received,
        "total_parts": total_parts,
        "status": "part_uploaded",
    }


def complete_chunked_upload(project_id: str, upload_id: str, owner_id: str = "demo") -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    manifest = load_chunked_manifest(project_id, upload_id)
    session_dir = partial_upload_dir(project_id, upload_id)
    total_parts = int(manifest.get("total_parts") or 0)
    expected_size = int(manifest.get("byte_size") or 0)
    parts = [session_dir / f"part-{index:06d}" for index in range(total_parts)]
    missing = [path.name for path in parts if not path.exists()]
    if missing:
        raise HTTPException(status_code=409, detail=f"Chunked upload is incomplete; missing {len(missing)} part(s)")

    textbook_id = str(manifest["textbook_id"])
    filename = str(manifest["filename"])
    destination = project_upload_dir(project_id) / f"{textbook_id}-{filename}"
    tmp_destination = destination.with_suffix(destination.suffix + ".tmp")
    bytes_written = 0
    try:
        with tmp_destination.open("wb") as out:
            for part_path in parts:
                with part_path.open("rb") as part:
                    while True:
                        chunk = part.read(configured_part_size())
                        if not chunk:
                            break
                        bytes_written += len(chunk)
                        if bytes_written > settings.max_upload_bytes:
                            raise upload_limit_error(observed_bytes=bytes_written)
                        out.write(chunk)
        if bytes_written != expected_size:
            raise HTTPException(
                status_code=409,
                detail=f"Chunked upload size mismatch: expected {expected_size} bytes, got {bytes_written} bytes",
            )
        tmp_destination.replace(destination)
    except BaseException:
        tmp_destination.unlink(missing_ok=True)
        raise
    shutil.rmtree(session_dir, ignore_errors=True)
    return record_textbook_upload(
        project_id,
        textbook_id,
        filename,
        destination,
        manifest.get("content_type") or "",
        bytes_written,
        upload_mode="chunked",
        extra={"parts": total_parts, "part_size": int(manifest.get("part_size") or configured_part_size())},
    )


def abort_chunked_upload(project_id: str, upload_id: str, owner_id: str = "demo") -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    session_dir = partial_upload_dir(project_id, upload_id)
    existed = session_dir.exists()
    shutil.rmtree(session_dir, ignore_errors=True)
    return {"upload_id": upload_id, "aborted": existed}


def list_project_textbooks(project_id: str, owner_id: str = "demo") -> list[dict[str, Any]]:
    get_project_row(project_id, owner_id)
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM textbooks WHERE project_id = ? ORDER BY created_at ASC",
            (project_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def create_task(project_id: str, task_type: str, request: dict[str, Any], owner_id: str = "demo") -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    task_id = "task-" + uuid.uuid4().hex[:12]
    timestamp = now_iso()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO tasks(id, project_id, type, status, progress, request_json, created_at, updated_at)
            VALUES (?, ?, ?, 'queued', 0, ?, ?, ?)
            """,
            (task_id, project_id, task_type, json.dumps(request, ensure_ascii=False), timestamp, timestamp),
        )
    return get_task(task_id)


def get_task(task_id: str) -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    task = row_to_dict(row)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task["request"] = json.loads(task.pop("request_json") or "{}")
    task["result"] = json.loads(task.pop("result_json") or "null")
    task["task_id"] = task["id"]
    task["status_url"] = f"/api/tasks/{task['id']}"
    return task


def update_task(task_id: str, **fields: Any) -> None:
    allowed = {"status", "progress", "result_json", "error", "updated_at"}
    payload = {key: value for key, value in fields.items() if key in allowed}
    payload["updated_at"] = now_iso()
    assignments = ", ".join(f"{key} = ?" for key in payload)
    with connect() as conn:
        conn.execute(f"UPDATE tasks SET {assignments} WHERE id = ?", (*payload.values(), task_id))


def start_graph_generation(project_id: str, request: dict[str, Any], owner_id: str = "demo") -> dict[str, Any]:
    task = create_task(project_id, "generate_graph", request, owner_id)
    thread = threading.Thread(target=run_graph_generation, args=(task["id"], project_id, request, owner_id), daemon=True)
    thread.start()
    return task


def book_title_from_filename(filename: str) -> str:
    return re.sub(r"^\d+[_-]?", "", Path(filename).stem).strip() or Path(filename).stem


def extract_text_file(path: Path, title: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> tuple[list[dict], dict]:
    text = normalize_text(path.read_text(encoding="utf-8", errors="ignore"))
    records = []
    for chunk_index, chunk in enumerate(chunk_text(text, chunk_size, overlap)):
        records.append(
            {
                "id": chunk_stable_id(title, 1, chunk_index, chunk),
                "book": title,
                "file": str(path),
                "page": 1,
                "chunk_index": chunk_index,
                "text": chunk,
                "char_count": len(chunk),
            }
        )
    stats = {
        "book": title,
        "file": str(path),
        "pages": 1,
        "processed_pages": 1,
        "extracted_pages": 1 if text else 0,
        "empty_pages": 0 if text else 1,
        "chunks": len(records),
    }
    return records, stats


def extract_docx_file(path: Path, title: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> tuple[list[dict], dict]:
    try:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Cannot read DOCX text: {path.name}") from exc

    root = ElementTree.fromstring(xml)
    pieces = []
    for node in root.iter():
        if node.tag.endswith("}t") and node.text:
            pieces.append(node.text)
    temp_path = settings.runtime_dir / "_docx_text" / f"{uuid.uuid4().hex}.txt"
    temp_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path.write_text(normalize_text(" ".join(pieces)), encoding="utf-8")
    try:
        return extract_text_file(temp_path, title, chunk_size, overlap)
    finally:
        temp_path.unlink(missing_ok=True)


def parser_config_summary() -> dict[str, Any]:
    return {
        "chunk_size": DEFAULT_CHUNK_SIZE,
        "overlap": DEFAULT_CHUNK_OVERLAP,
        "pdf_text_max_pages": settings.pdf_text_max_pages or None,
        "pdf_image_max_pages": settings.pdf_image_max_pages or None,
        "pdf_image_max_records": settings.pdf_image_max_records or None,
        "image_assets_enabled": settings.extract_image_assets,
        "pdf_image_asset_max_records": settings.pdf_image_asset_max_records or None,
        "pdf_image_asset_max_bytes": settings.pdf_image_asset_max_bytes or None,
    }


def update_textbook_status(textbook_id: str, status: str) -> None:
    with connect() as conn:
        conn.execute("UPDATE textbooks SET status = ? WHERE id = ?", (status, textbook_id))


def parser_status_for_uploaded(stats: dict[str, Any], image_stat: dict[str, Any]) -> str:
    statuses = {str(stats.get("parser_status") or ""), str(image_stat.get("parser_status") or "")}
    if any("error" in status for status in statuses):
        return "parsed_with_warnings"
    if any("limited" in status for status in statuses):
        return "parsed_limited"
    return "parsed"


def parser_summary_status(book_stats: list[dict[str, Any]], image_stats: list[dict[str, Any]]) -> str:
    statuses = [str(item.get("parser_status") or "") for item in [*book_stats, *image_stats]]
    if any("error" in status for status in statuses):
        return "succeeded_with_warnings"
    if any("limited" in status for status in statuses):
        return "limited"
    if not book_stats:
        return "empty"
    return "succeeded"


def parser_limit_warnings(book_stats: list[dict[str, Any]], image_stats: list[dict[str, Any]]) -> list[str]:
    warnings = []
    for stat in book_stats:
        if stat.get("skipped_pages"):
            warnings.append(
                f"{stat.get('book')}: text parser processed {stat.get('processed_pages')} of {stat.get('pages')} pages; "
                "set POINTPOINT_PDF_TEXT_MAX_PAGES=0 for a full run."
            )
        if stat.get("page_error_count"):
            warnings.append(f"{stat.get('book')}: text parser had {stat.get('page_error_count')} page errors.")
    for stat in image_stats:
        if stat.get("skipped_pages"):
            warnings.append(
                f"{stat.get('book')}: image parser processed {stat.get('processed_pages')} of {stat.get('pages')} pages; "
                "set POINTPOINT_PDF_IMAGE_MAX_PAGES=0 for a full image scan."
            )
        if stat.get("image_record_limit_reached"):
            warnings.append(
                f"{stat.get('book')}: image inventory stopped at {stat.get('image_record_limit')} records; "
                "set POINTPOINT_PDF_IMAGE_MAX_RECORDS=0 for a full image inventory."
            )
        if stat.get("asset_export") == "disabled" and stat.get("images"):
            warnings.append(
                f"{stat.get('book')}: image assets were not exported by default; set "
                "POINTPOINT_PDF_IMAGE_ASSETS_ENABLED=1 to write private image bytes."
            )
    return warnings


def uploaded_parse_failure_message(path: Path, exc: BaseException) -> str:
    return (
        f"Failed to parse uploaded textbook {path.name}: {str(exc) or exc.__class__.__name__}. "
        "For large PDFs, keep the upload but lower parser work with POINTPOINT_PDF_TEXT_MAX_PAGES, "
        "POINTPOINT_PDF_IMAGE_MAX_PAGES, and POINTPOINT_PDF_IMAGE_MAX_RECORDS; set page limits to 0 only "
        "for a full run with enough time, memory, and disk."
    )


def compile_project_inputs(
    project_id: str,
    request: dict[str, Any],
    owner_id: str = "demo",
) -> tuple[Path, Path, Path, list[str], dict[str, Any]]:
    """Parse uploaded project files into private runtime artifacts for graph generation."""

    uploaded = list_project_textbooks(project_id, owner_id)
    if not uploaded:
        return (
            resolve_input_path(request.get("chunks_path"), settings.chunks_path),
            resolve_input_path(request.get("manifest_path"), settings.manifest_path),
            resolve_input_path(request.get("images_path"), settings.images_path),
            request.get("include_books") or [],
            {
                "mode": "prebuilt_artifacts",
                "status": "prebuilt",
                "config": parser_config_summary(),
                "warnings": [],
            },
        )

    work_dir = settings.artifact_dir / project_id / "source"
    work_dir.mkdir(parents=True, exist_ok=True)
    chunks_path = work_dir / "textbook_chunks.jsonl"
    manifest_path = work_dir / "textbook_manifest.json"
    images_path = work_dir / "textbook_images.jsonl"
    image_manifest_path = work_dir / "textbook_images_manifest.json"
    all_records: list[dict[str, Any]] = []
    all_image_records: list[dict[str, Any]] = []
    book_stats: list[dict[str, Any]] = []
    image_stats: list[dict[str, Any]] = []
    parser_config = parser_config_summary()

    for item in uploaded:
        path = Path(item["storage_path"])
        title = book_title_from_filename(item["filename"])
        suffix = path.suffix.lower()
        update_textbook_status(item["id"], "parsing")
        try:
            if suffix == ".pdf":
                records, stats = extract_textbook_file(
                    path,
                    title,
                    DEFAULT_CHUNK_SIZE,
                    DEFAULT_CHUNK_OVERLAP,
                    settings.pdf_text_max_pages,
                )
                asset_dir = work_dir / "image_assets" if settings.extract_image_assets else None
                image_records, image_stat = extract_pdf_images(
                    path,
                    settings.pdf_image_max_pages,
                    asset_dir,
                    max_images=settings.pdf_image_max_records,
                    asset_max_records=settings.pdf_image_asset_max_records,
                    asset_max_bytes=settings.pdf_image_asset_max_bytes,
                )
                for record in records:
                    record["book"] = title
                    record["file"] = str(path)
                for record in image_records:
                    record["book"] = title
                    record["file"] = str(path)
                    if record.get("asset_path"):
                        record["asset_url"] = f"/api/projects/{project_id}/images/{record['id']}/asset"
                stats["book"] = title
                stats["file"] = str(path)
                image_stat["book"] = title
                image_stat["file"] = str(path)
            elif suffix in {".txt", ".md"}:
                records, stats = extract_text_file(path, title)
                stats["parser"] = "plain_text"
                stats["parser_status"] = "succeeded" if records else "no_extractable_text"
                stats["skipped_pages"] = 0
                image_records = []
                image_stat = {
                    "book": title,
                    "file": str(path),
                    "pages": 1,
                    "processed_pages": 1,
                    "pages_with_images": 0,
                    "images": 0,
                    "parser": "not_applicable",
                    "parser_status": "not_applicable",
                    "asset_export": "not_applicable",
                }
            elif suffix in {".csv", ".xlsx", ".xls"}:
                records, stats = extract_textbook_file(path, title, DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP)
                stats["skipped_pages"] = 0
                image_records = []
                image_stat = {
                    "book": title,
                    "file": str(path),
                    "pages": stats.get("pages", 1),
                    "processed_pages": stats.get("processed_pages", stats.get("pages", 1)),
                    "pages_with_images": 0,
                    "images": 0,
                    "parser": "not_applicable",
                    "parser_status": "not_applicable",
                    "asset_export": "not_applicable",
                }
            elif suffix == ".docx":
                records, stats = extract_docx_file(path, title)
                stats["parser"] = "docx_xml"
                stats["parser_status"] = "succeeded" if records else "no_extractable_text"
                stats["skipped_pages"] = 0
                image_records = []
                image_stat = {
                    "book": title,
                    "file": str(path),
                    "pages": 1,
                    "processed_pages": 1,
                    "pages_with_images": 0,
                    "images": 0,
                    "parser": "not_applicable",
                    "parser_status": "not_applicable",
                    "asset_export": "not_applicable",
                }
            else:
                raise ValueError(f"Unsupported uploaded file extension: {suffix}")
        except BaseException as exc:
            if isinstance(exc, KeyboardInterrupt):
                raise
            update_textbook_status(item["id"], "parse_failed")
            raise RuntimeError(uploaded_parse_failure_message(path, exc)) from exc
        update_textbook_status(item["id"], parser_status_for_uploaded(stats, image_stat))
        all_records.extend(records)
        all_image_records.extend(image_records)
        book_stats.append(stats)
        image_stats.append(image_stat)

    with chunks_path.open("w", encoding="utf-8") as out:
        for record in all_records:
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    with images_path.open("w", encoding="utf-8") as out:
        for record in all_image_records:
            out.write(json.dumps(record, ensure_ascii=False) + "\n")

    manifest = {
        "input_dir": str(settings.upload_dir / project_id),
        "output": str(chunks_path),
        "chunk_size": DEFAULT_CHUNK_SIZE,
        "overlap": DEFAULT_CHUNK_OVERLAP,
        "books": book_stats,
        "total_books": len(book_stats),
        "total_chunks": len(all_records),
        "runtime_project": project_id,
        "parser_config": parser_config,
        "parser_status": parser_summary_status(book_stats, image_stats),
        "parser_warnings": parser_limit_warnings(book_stats, image_stats),
    }
    image_manifest = {
        "input_dir": str(settings.upload_dir / project_id),
        "output": str(images_path),
        "books": image_stats,
        "total_books": len(image_stats),
        "total_images": len(all_image_records),
        "public_payload": "metadata_only",
        "runtime_project": project_id,
        "parser_config": parser_config,
        "parser_status": parser_summary_status(book_stats, image_stats),
        "parser_warnings": parser_limit_warnings(book_stats, image_stats),
    }
    write_json(manifest_path, manifest)
    write_json(image_manifest_path, image_manifest)
    include_books = request.get("include_books") or [stat["book"] for stat in book_stats]
    parser_summary = {
        "mode": "uploaded_runtime",
        "status": parser_summary_status(book_stats, image_stats),
        "config": parser_config,
        "books": book_stats,
        "images": image_stats,
        "totals": {
            "books": len(book_stats),
            "chunks": len(all_records),
            "image_records": len(all_image_records),
        },
        "warnings": parser_limit_warnings(book_stats, image_stats),
    }
    return chunks_path, manifest_path, images_path, include_books, parser_summary


def resolve_input_path(value: str | None, default: Path) -> Path:
    if not value:
        return default
    path = Path(value)
    if not path.is_absolute():
        path = settings.root_dir / path
    try:
        path.resolve().relative_to(settings.root_dir.resolve())
    except ValueError as exc:
        raise ValueError("Input path must stay inside the project workspace") from exc
    return path


def record_source_artifacts(project_id: str, task_id: str, chunks_path: Path, manifest_path: Path, images_path: Path) -> None:
    artifacts = [
        ("source_chunks", chunks_path),
        ("source_manifest", manifest_path),
        ("image_inventory", images_path),
    ]
    for artifact_type, path in artifacts:
        if path.exists():
            record_project_artifact(
                project_id,
                artifact_type,
                path,
                summary={"byte_size": path.stat().st_size},
                task_id=task_id,
            )


def record_retrieval_artifacts(project_id: str, task_id: str, retrieval_result: dict[str, Any]) -> None:
    status = "failed" if retrieval_result.get("status") == "failed" else "ready"
    summary = {
        "chunks": retrieval_result.get("chunks"),
        "aliases": retrieval_result.get("aliases"),
        "embedding": retrieval_result.get("embedding", {}),
        "fallback": retrieval_result.get("fallback"),
        "error": retrieval_result.get("error"),
    }
    index_path = retrieval_result.get("index_path")
    if index_path:
        record_project_artifact(project_id, "retrieval_index", index_path, status=status, summary=summary, task_id=task_id)
    alias_path = retrieval_result.get("alias_path")
    if alias_path:
        record_project_artifact(project_id, "retrieval_aliases", alias_path, status=status, summary=summary, task_id=task_id)


def record_section_summary_artifact(project_id: str, task_id: str, summary_result: dict[str, Any]) -> None:
    path = summary_result.get("path")
    if not path:
        return
    status = "ready" if summary_result.get("status") == "succeeded" else "failed"
    record_project_artifact(project_id, "section_summary_tree", path, status=status, summary=summary_result, task_id=task_id)


def generation_error_message(exc: BaseException) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if isinstance(exc, MemoryError):
        message = (
            "Graph generation ran out of memory. Lower POINTPOINT_PDF_TEXT_MAX_PAGES, "
            "POINTPOINT_PDF_IMAGE_MAX_PAGES, or POINTPOINT_PDF_IMAGE_MAX_RECORDS before retrying."
        )
    if len(message) > 1800:
        message = message[:1800] + "..."
    return message


def run_graph_generation(task_id: str, project_id: str, request: dict[str, Any], owner_id: str = "demo") -> None:
    try:
        update_task(task_id, status="running", progress=0.1)
        chunks_path, manifest_path, images_path, include_books, parser_summary = compile_project_inputs(
            project_id,
            request,
            owner_id,
        )
        record_source_artifacts(project_id, task_id, chunks_path, manifest_path, images_path)
        if isinstance(include_books, str):
            include_books = parse_include_books(include_books)
        payload = build_payload(chunks_path, manifest_path, images_path, include_books)
        update_task(task_id, status="running", progress=0.75)
        out_path = artifact_path(project_id)
        write_json(out_path, payload)
        record_project_artifact(
            project_id,
            "graph_payload",
            out_path,
            summary=payload_summary_from_payload(payload),
            task_id=task_id,
        )
        retrieval_result = build_project_retrieval_index(project_id, chunks_path, include_books)
        record_retrieval_artifacts(project_id, task_id, retrieval_result)
        summary_result = build_project_section_summaries(project_id, chunks_path, include_books)
        record_section_summary_artifact(project_id, task_id, summary_result)
        update_task(task_id, status="running", progress=0.85)
        timestamp = now_iso()
        with connect() as conn:
            conn.execute(
                "UPDATE projects SET payload_path = ?, updated_at = ? WHERE id = ?",
                (str(out_path), timestamp, project_id),
            )
        result = {
            "project_id": project_id,
            "artifact_path": str(out_path),
            "books": len(payload.get("books", [])),
            "nodes": len(payload.get("graph", {}).get("nodes", [])),
            "decisions": len(payload.get("integration", {}).get("decisions", [])),
            "stats": payload.get("integration", {}).get("stats", {}),
            "parser": parser_summary,
            "retrieval": retrieval_result,
            "section_summaries": summary_result,
        }
        update_task(task_id, status="succeeded", progress=1.0, result_json=json.dumps(result, ensure_ascii=False), error=None)
    except BaseException as exc:  # noqa: BLE001 - task errors must be persisted for polling clients.
        if isinstance(exc, KeyboardInterrupt):
            raise
        update_task(task_id, status="failed", progress=1.0, error=generation_error_message(exc))


def build_project_retrieval_index(project_id: str, chunks_path: Path, include_books: list[str] | None = None) -> dict[str, Any]:
    """Build private project-level retrieval artifacts when graph generation runs."""

    index_path = settings.artifact_dir / project_id / "source" / "retrieval_index.sqlite"
    alias_path = settings.artifact_dir / project_id / "source" / "retrieval_aliases.json"
    try:
        return build_retrieval_index(
            chunks_path,
            index_path,
            alias_path,
            with_embeddings=settings.embedding_enabled,
            embedding_batch_size=settings.embedding_batch_size,
            embedding_text_chars=settings.embedding_text_chars,
            embedding_dimensions=settings.embedding_dimensions,
            include_books={str(book) for book in include_books or [] if str(book).strip()},
        )
    except Exception as exc:  # noqa: BLE001 - graph generation must still succeed with payload fallback.
        return {
            "index_path": str(index_path),
            "alias_path": str(alias_path),
            "status": "failed",
            "error": str(exc),
            "fallback": "payload_short_excerpts",
        }


def build_project_section_summaries(project_id: str, chunks_path: Path, include_books: list[str] | set[str]) -> dict[str, Any]:
    """Build private book/chapter/page summary tree artifacts for a project."""

    out_path = settings.artifact_dir / project_id / "source" / "section_summary_tree.json"
    include = {str(book).strip() for book in include_books if str(book).strip()}
    try:
        artifact = build_summary_tree(chunks_path, output_path=out_path, input_format="chunks", include_books=include)
        write_summary_tree(out_path, artifact)
        stats = artifact.get("source_stats", {})
        return {
            "status": "succeeded",
            "path": str(out_path),
            "book_count": stats.get("book_count", 0),
            "chapter_count": stats.get("chapter_count", 0),
            "page_count": stats.get("page_count", 0),
            "chunk_count": stats.get("chunk_count", 0),
            "compression_signal": artifact.get("compression_signal", {}),
        }
    except Exception as exc:  # noqa: BLE001 - graph generation must still succeed without summaries.
        return {
            "status": "failed",
            "path": str(out_path),
            "error": str(exc),
            "fallback": "graph_payload_without_section_summary_tree",
        }


def get_project_graph(project_id: str, owner_id: str = "demo") -> dict[str, Any]:
    payload, path = payload_for_project(project_id, owner_id)
    return {
        "project_id": project_id,
        "artifact": str(path),
        "public_copyright_boundary": payload.get("granularity", {}).get("publicCopyrightBoundary"),
        "payload": payload,
    }


def get_image_asset(project_id: str, image_id: str, owner_id: str = "demo") -> tuple[Path, str]:
    get_project_row(project_id, owner_id)
    images_path = settings.artifact_dir / project_id / "source" / "textbook_images.jsonl"
    if not images_path.exists():
        raise HTTPException(status_code=404, detail="Project has no image inventory")
    for line in images_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("id") != image_id:
            continue
        asset_path = Path(record.get("asset_path") or "")
        if not asset_path.exists():
            raise HTTPException(status_code=404, detail="Image asset is not available for this figure")
        try:
            asset_path.resolve().relative_to(settings.artifact_dir.resolve())
        except ValueError as exc:
            raise HTTPException(status_code=403, detail="Image asset path is outside runtime artifacts") from exc
        return asset_path, record.get("asset_mime_type") or "application/octet-stream"
    raise HTTPException(status_code=404, detail="Image figure not found")


def image_inventory_path(project_id: str) -> Path:
    return settings.artifact_dir / project_id / "source" / "textbook_images.jsonl"


def read_image_inventory(project_id: str) -> list[dict[str, Any]]:
    path = image_inventory_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project has no image inventory")
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def write_image_inventory(project_id: str, records: list[dict[str, Any]]) -> None:
    path = image_inventory_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        for record in records:
            out.write(json.dumps(record, ensure_ascii=False) + "\n")


def analyze_image(project_id: str, image_id: str, request: dict[str, Any], owner_id: str = "demo") -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    records = read_image_inventory(project_id)
    target_index = next((idx for idx, item in enumerate(records) if item.get("id") == image_id), None)
    if target_index is None:
        raise HTTPException(status_code=404, detail="Image figure not found")
    record = records[target_index]
    if record.get("vlm_status") == "succeeded" and not request.get("force"):
        return {"project_id": project_id, "image_id": image_id, "cached": True, "analysis": record}

    path, media_type = get_image_asset(project_id, image_id, owner_id)
    analysis = analyze_image_with_codex_local(path, media_type, request.get("prompt"))
    updated = {
        **record,
        **analysis,
        "vlm_updated_at": now_iso(),
    }
    records[target_index] = updated
    write_image_inventory(project_id, records)
    return {"project_id": project_id, "image_id": image_id, "cached": False, "analysis": updated}


def log_rag_query(project_id: str, question: str, top_k: int, result: dict[str, Any]) -> dict[str, Any]:
    log_id = "rag-" + uuid.uuid4().hex[:12]
    timestamp = now_iso()
    pipeline = result.get("pipeline") or {}
    citations = result.get("citations") or []
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO rag_query_logs(id, project_id, question, top_k, retriever, citation_count, pipeline_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                log_id,
                project_id,
                question,
                top_k,
                str(pipeline.get("retriever") or ""),
                len(citations),
                json.dumps(pipeline, ensure_ascii=False, sort_keys=True),
                timestamp,
            ),
        )
    return {
        "id": log_id,
        "project_id": project_id,
        "question": question,
        "top_k": top_k,
        "retriever": pipeline.get("retriever"),
        "citation_count": len(citations),
        "created_at": timestamp,
    }


def list_rag_query_logs(project_id: str, owner_id: str = "demo", limit: int = 20) -> list[dict[str, Any]]:
    get_project_row(project_id, owner_id)
    limit = min(max(int(limit), 1), 100)
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM rag_query_logs
            WHERE project_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (project_id, limit),
        ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["pipeline"] = parse_json_field(item.pop("pipeline_json", "{}"), {})
        items.append(item)
    return items


def rag_query(project_id: str, question: str, top_k: int = 5, owner_id: str = "demo") -> dict[str, Any]:
    payload, payload_path = payload_for_project(project_id, owner_id)
    index_path, alias_path = retrieval_artifacts_for_payload(payload_path)
    result = answer_question(
        payload,
        question,
        top_k,
        str(index_path) if index_path else None,
        str(alias_path) if alias_path else None,
    )
    result["query_log"] = log_rag_query(project_id, question, top_k, result)
    return result


def lui_query(project_id: str, question: str, top_k: int = 6, owner_id: str = "demo") -> dict[str, Any]:
    payload, payload_path = payload_for_project(project_id, owner_id)
    index_path, alias_path = retrieval_artifacts_for_payload(payload_path)
    result = answer_lui_question(
        payload,
        question,
        top_k,
        str(index_path) if index_path else None,
        str(alias_path) if alias_path else None,
    )
    result["query_log"] = log_rag_query(project_id, question, top_k, result)
    return result


def retrieval_artifacts_for_payload(payload_path: Path) -> tuple[Path | None, Path | None]:
    """Prefer project-local retrieval artifacts, then fall back to repo-local defaults."""

    candidates = [
        (
            payload_path.parent / "retrieval_index.sqlite",
            payload_path.parent / "retrieval_aliases.json",
        ),
        (
            payload_path.parent / "source" / "retrieval_index.sqlite",
            payload_path.parent / "source" / "retrieval_aliases.json",
        ),
        (
            settings.root_dir / "data" / "retrieval_index.sqlite",
            settings.root_dir / "data" / "retrieval_aliases.json",
        ),
    ]
    for index, alias in candidates:
        if index.exists():
            return index, alias if alias.exists() else None
    for _, alias in candidates:
        if alias.exists():
            return None, alias
    return None, None


def list_feedback_messages(project_id: str, owner_id: str = "demo", limit: int = 100) -> list[dict[str, Any]]:
    get_project_row(project_id, owner_id)
    limit = min(max(int(limit), 1), 200)
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM feedback_messages
            WHERE project_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (project_id, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def infer_feedback_semantics(action: str, note: str, semantic_intent: str | None = None) -> dict[str, str]:
    normalized = re.sub(r"\s+", "", (note or "").lower())
    requested = str(action or "").lower()
    inferred_action = requested if requested in {"merge", "keep", "remove"} else ""
    intent = semantic_intent or f"button-{requested or 'unknown'}"
    says_keep = bool(re.search(r"不要(删除|隐藏|移除|去掉)|别(删|隐藏)|保留|恢复|留下|keep|restore", normalized))
    says_split = bool(re.search(r"不要合并|不应合并|不能合并|拆分|分开|独立|单列|独立说明|split|separate", normalized))
    says_remove = bool(re.search(r"删除|隐藏|移除|去掉|去除|不展示|remove|hide|drop", normalized))
    says_merge = bool(re.search(r"合并|归并|融合|压缩到|并入|merge|combine", normalized))
    says_accept = bool(re.search(r"确认|同意|通过|正确|接受|approve|accept", normalized))
    if requested in {"auto", "semantic", ""}:
        if says_split:
            inferred_action = "keep"
            intent = semantic_intent or "split-or-independent"
        elif says_keep:
            inferred_action = "keep"
            intent = semantic_intent or "keep-or-restore"
        elif says_remove:
            inferred_action = "remove"
            intent = semantic_intent or "remove-or-hide"
        elif says_merge:
            inferred_action = "merge"
            intent = semantic_intent or "merge"
        elif says_accept:
            inferred_action = "keep"
            intent = semantic_intent or "accept-current"
    elif says_split and requested == "merge":
        inferred_action = "keep"
        intent = semantic_intent or "note-overrode-merge"
    elif says_keep and requested == "remove":
        inferred_action = "keep"
        intent = semantic_intent or "note-overrode-remove"
    if inferred_action not in {"merge", "keep", "remove"}:
        inferred_action = "keep"
    return {
        "action": inferred_action,
        "semantic_intent": intent,
        "semantic_status": f"语义:{intent}",
    }


def apply_feedback_to_payload_graph(payload: dict[str, Any], decision: dict[str, Any], action: str) -> None:
    related_ids = {
        str(item)
        for item in [decision.get("resultNodeId"), *list(decision.get("affectedNodeIds") or [])]
        if item
    }
    if not related_ids:
        return
    nodes = payload.get("graph", {}).get("nodes", [])
    if action == "remove":
        for node in nodes:
            if str(node.get("id")) in related_ids:
                node["status"] = "removed"
                node["teacher_hidden"] = True
        return
    for node in nodes:
        if str(node.get("id")) in related_ids and node.get("status") == "removed":
            node["status"] = "active"
            node["teacher_hidden"] = False
    if action != "merge":
        return
    source = next((item for item in decision.get("affectedNodeIds") or [] if item), None)
    target = decision.get("resultNodeId")
    if not source or not target or source == target:
        return
    edge_id = f"feedback-edge-{decision.get('id')}"
    edges = payload.setdefault("graph", {}).setdefault("edges", [])
    if not any(edge.get("id") == edge_id for edge in edges):
        edges.insert(0, {"id": edge_id, "source": source, "target": target, "type": "teacher-feedback", "weight": 0.77})


def persist_feedback(project_id: str, request: dict[str, Any], owner_id: str = "demo") -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    payload, path = payload_for_project(project_id, owner_id)
    decision = next(
        (
            item
            for item in payload.get("integration", {}).get("decisions", [])
            if item.get("id") == request["decision_id"]
        ),
        None,
    )
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found in project graph")

    feedback_id = "fb-" + uuid.uuid4().hex[:12]
    timestamp = now_iso()
    note = request.get("note", "")
    author = request.get("author", "teacher")
    semantic = infer_feedback_semantics(request.get("action", ""), note, request.get("semantic_intent"))
    action = semantic["action"]
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO feedback(id, project_id, decision_id, action, status, note, author, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                feedback_id,
                project_id,
                request["decision_id"],
                action,
                request.get("status"),
                note,
                author,
                timestamp,
            ),
        )
        conn.executemany(
            """
            INSERT INTO feedback_messages(id, project_id, feedback_id, decision_id, role, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "msg-" + uuid.uuid4().hex[:12],
                    project_id,
                    feedback_id,
                    request["decision_id"],
                    "teacher",
                    note or f"{author} requested {action} on {request['decision_id']}",
                    timestamp,
                ),
                (
                    "msg-" + uuid.uuid4().hex[:12],
                    project_id,
                    feedback_id,
                    request["decision_id"],
                    "system",
                    (
                        f"Applied feedback action={action} status={request.get('status') or 'unchanged'} "
                        f"semantic={semantic['semantic_intent']}"
                    ),
                    timestamp,
                ),
            ],
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (timestamp, project_id))

    if request.get("status"):
        decision["status"] = request["status"]
    decision["action"] = action
    decision["semanticStatus"] = semantic["semantic_status"]
    apply_feedback_to_payload_graph(payload, decision, action)
    decision.setdefault("feedbackHistory", []).append(
        {
            "id": feedback_id,
            "by": author,
            "action": action,
            "status": request.get("status"),
            "note": note,
            "semanticIntent": semantic["semantic_intent"],
            "at": timestamp,
        }
    )
    write_json(path, payload)
    return {
        "id": feedback_id,
        "project_id": project_id,
        "decision": decision,
        "messages": list_feedback_messages(project_id, owner_id)[-2:],
    }


def reset_runtime_for_tests() -> None:
    if settings.runtime_dir.exists():
        shutil.rmtree(settings.runtime_dir)
