"""Pydantic request/response models."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


TaskStatus = Literal["queued", "running", "succeeded", "failed"]


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)


class GenerateGraphRequest(BaseModel):
    include_books: list[str] = Field(default_factory=list)
    chunks_path: str | None = None
    manifest_path: str | None = None
    images_path: str | None = None


class ChunkedUploadInitRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=240)
    byte_size: int = Field(ge=0)
    content_type: str = Field(default="", max_length=120)
    part_size: int | None = Field(default=None, ge=1)


class RagQueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=12)


class LuiQueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=800)
    top_k: int = Field(default=6, ge=1, le=12)


class ImageAnalyzeRequest(BaseModel):
    prompt: str | None = Field(default=None, max_length=2000)
    force: bool = False


class FeedbackRequest(BaseModel):
    decision_id: str = Field(min_length=1, max_length=120)
    action: str = Field(min_length=1, max_length=80)
    status: str | None = Field(default=None, max_length=40)
    note: str = Field(default="", max_length=1000)
    semantic_intent: str | None = Field(default=None, max_length=120)
    author: str = Field(default="teacher", max_length=80)


class RagCitation(BaseModel):
    chunk_id: str
    book_title: str
    page: int
    excerpt: str
    score: float


class RagQueryResponse(BaseModel):
    question: str
    answer: str
    citations: list[RagCitation]
    graph_hits: list[dict[str, Any]]
    safety_note: str
