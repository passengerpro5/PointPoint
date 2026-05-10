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
from typing import Any
from xml.etree import ElementTree

from fastapi import HTTPException, UploadFile

from scripts.build_pointpoint_demo import build_payload, parse_include_books
from scripts.extract_textbook_chunks import chunk_text, extract_pdf, normalize_text, stable_id as chunk_stable_id
from scripts.extract_textbook_images import extract_pdf_images

from .config import settings
from .db import connect, row_to_dict
from .rag import answer_question
from .vision import analyze_image_with_codex_local


DEFAULT_PROJECT_ID = "default"
SAFE_UPLOAD_EXTENSIONS = {".pdf", ".txt", ".md", ".docx"}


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
            return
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


def upload_textbook(project_id: str, file: UploadFile, owner_id: str = "demo") -> dict[str, Any]:
    get_project_row(project_id, owner_id, write=True)
    filename = sanitize_filename(file.filename or "")
    suffix = Path(filename).suffix.lower()
    if suffix not in SAFE_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file extension: {suffix or '(none)'}")
    textbook_id = "tb-" + uuid.uuid4().hex[:12]
    project_dir = settings.upload_dir / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    destination = project_dir / f"{textbook_id}-{filename}"
    bytes_written = 0
    with destination.open("wb") as out:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            bytes_written += len(chunk)
            if bytes_written > settings.max_upload_bytes:
                out.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="Uploaded file exceeds configured limit")
            out.write(chunk)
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
                file.content_type or "",
                bytes_written,
                "uploaded",
                timestamp,
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (timestamp, project_id))
    return {
        "id": textbook_id,
        "project_id": project_id,
        "filename": filename,
        "byte_size": bytes_written,
        "content_type": file.content_type,
        "status": "uploaded",
        "stored_locally": True,
        "public_payload": "metadata_only",
    }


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


def extract_text_file(path: Path, title: str, chunk_size: int = 900, overlap: int = 120) -> tuple[list[dict], dict]:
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


def extract_docx_file(path: Path, title: str, chunk_size: int = 900, overlap: int = 120) -> tuple[list[dict], dict]:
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


def compile_project_inputs(project_id: str, request: dict[str, Any], owner_id: str = "demo") -> tuple[Path, Path, Path, list[str]]:
    """Parse uploaded project files into private runtime artifacts for graph generation."""

    uploaded = list_project_textbooks(project_id, owner_id)
    if not uploaded:
        return (
            resolve_input_path(request.get("chunks_path"), settings.chunks_path),
            resolve_input_path(request.get("manifest_path"), settings.manifest_path),
            resolve_input_path(request.get("images_path"), settings.images_path),
            request.get("include_books") or [],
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

    for item in uploaded:
        path = Path(item["storage_path"])
        title = book_title_from_filename(item["filename"])
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            records, stats = extract_pdf(path, 900, 120, 0)
            image_records, image_stat = extract_pdf_images(path, 0, work_dir / "image_assets")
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
            image_records = []
            image_stat = {
                "book": title,
                "file": str(path),
                "pages": 1,
                "processed_pages": 1,
                "pages_with_images": 0,
                "images": 0,
            }
        elif suffix == ".docx":
            records, stats = extract_docx_file(path, title)
            image_records = []
            image_stat = {
                "book": title,
                "file": str(path),
                "pages": 1,
                "processed_pages": 1,
                "pages_with_images": 0,
                "images": 0,
            }
        else:
            raise ValueError(f"Unsupported uploaded file extension: {suffix}")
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
        "chunk_size": 900,
        "overlap": 120,
        "books": book_stats,
        "total_books": len(book_stats),
        "total_chunks": len(all_records),
        "runtime_project": project_id,
    }
    image_manifest = {
        "input_dir": str(settings.upload_dir / project_id),
        "output": str(images_path),
        "books": image_stats,
        "total_books": len(image_stats),
        "total_images": len(all_image_records),
        "public_payload": "metadata_only",
        "runtime_project": project_id,
    }
    write_json(manifest_path, manifest)
    write_json(image_manifest_path, image_manifest)
    include_books = request.get("include_books") or [stat["book"] for stat in book_stats]
    return chunks_path, manifest_path, images_path, include_books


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


def run_graph_generation(task_id: str, project_id: str, request: dict[str, Any], owner_id: str = "demo") -> None:
    try:
        update_task(task_id, status="running", progress=0.1)
        chunks_path, manifest_path, images_path, include_books = compile_project_inputs(project_id, request, owner_id)
        if isinstance(include_books, str):
            include_books = parse_include_books(include_books)
        payload = build_payload(chunks_path, manifest_path, images_path, include_books)
        update_task(task_id, status="running", progress=0.8)
        out_path = artifact_path(project_id)
        write_json(out_path, payload)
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
        }
        update_task(task_id, status="succeeded", progress=1.0, result_json=json.dumps(result, ensure_ascii=False), error=None)
    except BaseException as exc:  # noqa: BLE001 - task errors must be persisted for polling clients.
        if isinstance(exc, KeyboardInterrupt):
            raise
        update_task(task_id, status="failed", progress=1.0, error=str(exc))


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


def rag_query(project_id: str, question: str, top_k: int = 5, owner_id: str = "demo") -> dict[str, Any]:
    payload, _ = payload_for_project(project_id, owner_id)
    return answer_question(payload, question, top_k)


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
                request["action"],
                request.get("status"),
                request.get("note", ""),
                request.get("author", "teacher"),
                timestamp,
            ),
        )
        conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (timestamp, project_id))

    if request.get("status"):
        decision["status"] = request["status"]
    decision.setdefault("feedbackHistory", []).append(
        {
            "id": feedback_id,
            "by": request.get("author", "teacher"),
            "action": request["action"],
            "status": request.get("status"),
            "note": request.get("note", ""),
            "at": timestamp,
        }
    )
    write_json(path, payload)
    return {"id": feedback_id, "project_id": project_id, "decision": decision}


def reset_runtime_for_tests() -> None:
    if settings.runtime_dir.exists():
        shutil.rmtree(settings.runtime_dir)
