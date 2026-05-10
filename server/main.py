"""FastAPI application entrypoint for the PointPoint backend."""

from __future__ import annotations

import math
import re

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .schemas import (
    ChunkedUploadInitRequest,
    FeedbackRequest,
    GenerateGraphRequest,
    ImageAnalyzeRequest,
    LuiQueryRequest,
    ProjectCreate,
    RagQueryRequest,
)
from .services import (
    abort_chunked_upload,
    analyze_image,
    complete_chunked_upload,
    create_project,
    ensure_default_project,
    get_image_asset,
    get_project,
    get_project_graph,
    get_task,
    list_feedback_messages,
    list_project_artifacts,
    list_project_textbooks,
    list_projects,
    list_rag_query_logs,
    lui_query,
    persist_feedback,
    rag_query,
    start_graph_generation,
    init_chunked_upload,
    upload_limit_error,
    upload_textbook_chunk,
    upload_textbook_stream,
    upload_textbook,
)


app = FastAPI(title=settings.app_name, version=settings.api_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def actor_id(request: Request) -> str:
    raw = request.headers.get("x-pointpoint-user") or request.query_params.get("user") or "demo"
    return re.sub(r"[^A-Za-z0-9_.@-]+", "_", raw).strip("._")[:80] or "demo"


def write_actor_id(request: Request) -> str:
    if settings.api_key and request.headers.get("x-api-key") != settings.api_key:
        raise HTTPException(status_code=401, detail="Missing or invalid X-API-Key")
    return actor_id(request)


def request_content_length(request: Request) -> int | None:
    raw = request.headers.get("content-length")
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def is_upload_body_request(request: Request) -> bool:
    path = request.url.path
    method = request.method.upper()
    if method == "POST" and re.fullmatch(r"/(?:api/)?projects/[^/]+/textbooks", path):
        return True
    if method == "PUT" and re.fullmatch(r"/(?:api/)?projects/[^/]+/textbooks/raw", path):
        return True
    return bool(
        method == "PUT"
        and re.fullmatch(r"/(?:api/)?projects/[^/]+/textbooks/chunked/[^/]+/parts/\d+", path)
    )


@app.middleware("http")
async def upload_content_length_preflight(request: Request, call_next):
    if is_upload_body_request(request):
        content_length = request_content_length(request)
        if content_length is not None:
            allowed_body_bytes = settings.max_upload_bytes
            if request.method.upper() == "POST":
                allowed_body_bytes += settings.upload_preflight_overhead_bytes
            if content_length > allowed_body_bytes:
                exc = upload_limit_error(content_length=content_length)
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": exc.detail,
                        "message": exc.detail,
                        "max_upload_bytes": settings.max_upload_bytes,
                        "content_length": content_length,
                    },
                )
    return await call_next(request)


@app.middleware("http")
async def no_store_frontend_assets(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in {"/", "/index.html"} or path.endswith((".html", ".js", ".css")):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


@app.on_event("startup")
def startup() -> None:
    init_db()
    ensure_default_project()


@app.get("/health")
@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "service": settings.app_name,
        "version": settings.api_version,
        "runtime_dir": str(settings.runtime_dir),
        "db": str(settings.db_path),
        "max_upload_bytes": settings.max_upload_bytes,
        "max_upload_mib": round(settings.max_upload_bytes / (1024 * 1024), 2),
        "limits": {
            "max_upload_bytes": settings.max_upload_bytes,
            "max_upload_mib": round(settings.max_upload_bytes / (1024 * 1024), 2),
            "upload_preflight_overhead_bytes": settings.upload_preflight_overhead_bytes,
            "upload_chunk_bytes": settings.upload_chunk_bytes,
            "upload_chunk_mib": round(settings.upload_chunk_bytes / (1024 * 1024), 2),
            "estimated_upload_parts_for_1gib": math.ceil((1024 * 1024 * 1024) / max(1, settings.upload_chunk_bytes)),
            "pdf_text_max_pages": settings.pdf_text_max_pages,
            "pdf_image_max_pages": settings.pdf_image_max_pages,
            "pdf_image_max_records": settings.pdf_image_max_records,
            "extract_image_assets": settings.extract_image_assets,
            "pdf_image_asset_max_records": settings.pdf_image_asset_max_records,
            "pdf_image_asset_max_bytes": settings.pdf_image_asset_max_bytes,
        },
    }


@app.get("/projects")
@app.get("/api/projects")
def projects(request: Request) -> dict:
    return {"items": list_projects(actor_id(request))}


@app.post("/projects", status_code=201)
@app.post("/api/projects", status_code=201)
def new_project(project: ProjectCreate, request: Request) -> dict:
    return create_project(project.name, project.description, write_actor_id(request))


@app.get("/projects/{project_id}")
@app.get("/api/projects/{project_id}")
def project_detail(project_id: str, request: Request) -> dict:
    return get_project(project_id, actor_id(request))


@app.get("/api/demo")
def demo() -> dict:
    return get_project_graph("default", "demo")


@app.get("/projects/{project_id}/textbooks")
@app.get("/api/projects/{project_id}/textbooks")
def project_textbooks(project_id: str, request: Request) -> dict:
    return {"items": list_project_textbooks(project_id, actor_id(request))}


@app.post("/projects/{project_id}/textbooks", status_code=201)
@app.post("/api/projects/{project_id}/textbooks", status_code=201)
def textbook_upload(project_id: str, request: Request, file: UploadFile = File(...)) -> dict:
    return upload_textbook(project_id, file, write_actor_id(request), request_content_length(request))


@app.put("/projects/{project_id}/textbooks/raw", status_code=201)
@app.put("/api/projects/{project_id}/textbooks/raw", status_code=201)
async def textbook_raw_upload(
    project_id: str,
    request: Request,
    filename: str = Query(..., min_length=1, max_length=240),
) -> dict:
    return await upload_textbook_stream(
        project_id,
        filename,
        request.headers.get("content-type") or "",
        request.stream(),
        write_actor_id(request),
        request_content_length(request),
    )


@app.post("/projects/{project_id}/textbooks/chunked/init", status_code=201)
@app.post("/api/projects/{project_id}/textbooks/chunked/init", status_code=201)
def textbook_chunked_upload_init(project_id: str, payload: ChunkedUploadInitRequest, request: Request) -> dict:
    return init_chunked_upload(
        project_id,
        payload.filename,
        payload.byte_size,
        payload.content_type,
        write_actor_id(request),
        payload.part_size,
    )


@app.put("/projects/{project_id}/textbooks/chunked/{upload_id}/parts/{part_index}", status_code=201)
@app.put("/api/projects/{project_id}/textbooks/chunked/{upload_id}/parts/{part_index}", status_code=201)
async def textbook_chunked_upload_part(project_id: str, upload_id: str, part_index: int, request: Request) -> dict:
    return await upload_textbook_chunk(
        project_id,
        upload_id,
        part_index,
        request.stream(),
        write_actor_id(request),
        request_content_length(request),
    )


@app.post("/projects/{project_id}/textbooks/chunked/{upload_id}/complete", status_code=201)
@app.post("/api/projects/{project_id}/textbooks/chunked/{upload_id}/complete", status_code=201)
def textbook_chunked_upload_complete(project_id: str, upload_id: str, request: Request) -> dict:
    return complete_chunked_upload(project_id, upload_id, write_actor_id(request))


@app.delete("/projects/{project_id}/textbooks/chunked/{upload_id}", status_code=200)
@app.delete("/api/projects/{project_id}/textbooks/chunked/{upload_id}", status_code=200)
def textbook_chunked_upload_abort(project_id: str, upload_id: str, request: Request) -> dict:
    return abort_chunked_upload(project_id, upload_id, write_actor_id(request))


@app.post("/projects/{project_id}/tasks/generate-graph", status_code=202)
@app.post("/api/projects/{project_id}/tasks/generate-graph", status_code=202)
def generate_graph(project_id: str, payload: GenerateGraphRequest, request: Request) -> dict:
    return start_graph_generation(project_id, payload.model_dump(), write_actor_id(request))


@app.get("/tasks/{task_id}")
@app.get("/api/tasks/{task_id}")
def task_status(task_id: str) -> dict:
    return get_task(task_id)


@app.get("/projects/{project_id}/graph")
@app.get("/api/projects/{project_id}/graph")
def project_graph(project_id: str, request: Request) -> dict:
    return get_project_graph(project_id, actor_id(request))


@app.get("/projects/{project_id}/artifacts")
@app.get("/api/projects/{project_id}/artifacts")
def project_artifacts(project_id: str, request: Request) -> dict:
    return {"items": list_project_artifacts(project_id, actor_id(request))}


@app.get("/projects/{project_id}/images/{image_id}/asset")
@app.get("/api/projects/{project_id}/images/{image_id}/asset")
def image_asset(project_id: str, image_id: str, request: Request) -> FileResponse:
    path, media_type = get_image_asset(project_id, image_id, actor_id(request))
    return FileResponse(path, media_type=media_type)


@app.post("/projects/{project_id}/images/{image_id}/analyze")
@app.post("/api/projects/{project_id}/images/{image_id}/analyze")
def analyze_project_image(project_id: str, image_id: str, payload: ImageAnalyzeRequest, request: Request) -> dict:
    return analyze_image(project_id, image_id, payload.model_dump(), write_actor_id(request))


@app.post("/projects/{project_id}/rag/query")
@app.post("/api/projects/{project_id}/rag/query")
def query_rag(project_id: str, payload: RagQueryRequest, request: Request) -> dict:
    return rag_query(project_id, payload.question, payload.top_k, actor_id(request))


@app.post("/projects/{project_id}/lui/query")
@app.post("/api/projects/{project_id}/lui/query")
def query_lui(project_id: str, payload: LuiQueryRequest, request: Request) -> dict:
    return lui_query(project_id, payload.question, payload.top_k, actor_id(request))


@app.get("/projects/{project_id}/rag/logs")
@app.get("/api/projects/{project_id}/rag/logs")
def rag_logs(project_id: str, request: Request, limit: int = 20) -> dict:
    return {"items": list_rag_query_logs(project_id, actor_id(request), limit)}


@app.post("/projects/{project_id}/feedback", status_code=201)
@app.post("/api/projects/{project_id}/feedback", status_code=201)
def feedback(project_id: str, payload: FeedbackRequest, request: Request) -> dict:
    return persist_feedback(project_id, payload.model_dump(), write_actor_id(request))


@app.get("/projects/{project_id}/feedback/messages")
@app.get("/api/projects/{project_id}/feedback/messages")
def feedback_messages(project_id: str, request: Request, limit: int = 100) -> dict:
    return {"items": list_feedback_messages(project_id, actor_id(request), limit)}


app.mount("/", StaticFiles(directory=settings.root_dir / "web", html=True), name="web")
