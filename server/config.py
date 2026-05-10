"""Runtime configuration for the PointPoint API service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_RUNTIME_DIR = Path(os.getenv("POINTPOINT_RUNTIME_DIR", ROOT_DIR / "runtime"))


@dataclass(frozen=True)
class Settings:
    app_name: str = "PointPoint API"
    api_version: str = "0.1.0"
    root_dir: Path = ROOT_DIR
    runtime_dir: Path = DEFAULT_RUNTIME_DIR
    db_path: Path = Path(os.getenv("POINTPOINT_DB_PATH", DEFAULT_RUNTIME_DIR / "pointpoint.sqlite3"))
    default_payload_path: Path = Path(
        os.getenv("POINTPOINT_DEFAULT_PAYLOAD", ROOT_DIR / "web" / "data" / "pointpoint_public_demo.json")
    )
    chunks_path: Path = ROOT_DIR / "data" / "textbook_chunks.jsonl"
    manifest_path: Path = ROOT_DIR / "data" / "textbook_manifest.json"
    images_path: Path = ROOT_DIR / "data" / "textbook_images.jsonl"
    max_upload_bytes: int = int(os.getenv("POINTPOINT_MAX_UPLOAD_BYTES", str(80 * 1024 * 1024)))
    api_key: str = os.getenv("POINTPOINT_API_KEY", "")
    llm_base_url: str = os.getenv("POINTPOINT_LLM_BASE_URL", "")
    llm_api_key: str = os.getenv("POINTPOINT_LLM_API_KEY", "")
    llm_model: str = os.getenv("POINTPOINT_LLM_MODEL", "")
    llm_timeout_seconds: int = int(os.getenv("POINTPOINT_LLM_TIMEOUT_SECONDS", "20"))
    codex_local_base_url: str = os.getenv("POINTPOINT_CODEX_LOCAL_BASE_URL", os.getenv("CODEX_LOCAL_BASE_URL", ""))
    codex_local_api_key: str = os.getenv("POINTPOINT_CODEX_LOCAL_API_KEY", "")
    vlm_model: str = os.getenv("POINTPOINT_VLM_MODEL", "gpt-5.5")
    vlm_reasoning_effort: str = os.getenv("POINTPOINT_VLM_REASONING_EFFORT", "high")
    vlm_timeout_seconds: int = int(os.getenv("POINTPOINT_VLM_TIMEOUT_SECONDS", "90"))

    @property
    def upload_dir(self) -> Path:
        return self.runtime_dir / "uploads"

    @property
    def artifact_dir(self) -> Path:
        return self.runtime_dir / "artifacts"


settings = Settings()
