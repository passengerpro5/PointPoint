"""FastAPI application entrypoint for the PointPoint backend."""

from __future__ import annotations

import re

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .schemas import FeedbackRequest, GenerateGraphRequest, ImageAnalyzeRequest, ProjectCreate, RagQueryRequest
from .services import (
    analyze_image,
    create_project,
    ensure_default_project,
    get_image_asset,
    get_project,
    get_project_graph,
    get_task,
    list_project_textbooks,
    list_projects,
    persist_feedback,
    rag_query,
    start_graph_generation,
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
    return upload_textbook(project_id, file, write_actor_id(request))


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


@app.post("/projects/{project_id}/feedback", status_code=201)
@app.post("/api/projects/{project_id}/feedback", status_code=201)
def feedback(project_id: str, payload: FeedbackRequest, request: Request) -> dict:
    return persist_feedback(project_id, payload.model_dump(), write_actor_id(request))


app.mount("/", StaticFiles(directory=settings.root_dir / "web", html=True), name="web")
