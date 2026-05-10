"""Runtime configuration for the PointPoint API service."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_RUNTIME_DIR = Path(os.getenv("POINTPOINT_RUNTIME_DIR", ROOT_DIR / "runtime"))
MIB = 1024 * 1024
GIB = 1024 * MIB
DEFAULT_MAX_UPLOAD_BYTES = 1536 * MIB
DEFAULT_UPLOAD_PREFLIGHT_OVERHEAD_BYTES = 8 * MIB


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int, minimum: int = 0) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    parsed = int(value)
    if parsed < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {parsed}")
    return parsed


def env_size_bytes(name: str, default: int, minimum: int = 1) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    raw = value.strip().replace("_", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([A-Za-z]*)", raw)
    if not match:
        raise ValueError(f"{name} must be a byte size like 1610612736, 1536MiB, or 1.5GiB")
    amount = float(match.group(1))
    unit = match.group(2).lower()
    multipliers = {
        "": 1,
        "b": 1,
        "k": 1024,
        "kb": 1024,
        "kib": 1024,
        "m": MIB,
        "mb": MIB,
        "mib": MIB,
        "g": GIB,
        "gb": GIB,
        "gib": GIB,
    }
    if unit not in multipliers:
        raise ValueError(f"{name} uses unsupported byte-size unit: {match.group(2)}")
    parsed = int(amount * multipliers[unit])
    if parsed < minimum:
        raise ValueError(f"{name} must be >= {minimum} bytes, got {parsed}")
    return parsed


def format_bytes(value: int) -> str:
    if value >= GIB:
        return f"{value / GIB:.2f} GiB ({value} bytes)"
    if value >= MIB:
        return f"{value / MIB:.2f} MiB ({value} bytes)"
    if value >= 1024:
        return f"{value / 1024:.2f} KiB ({value} bytes)"
    return f"{value} bytes"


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
    max_upload_bytes: int = env_size_bytes("POINTPOINT_MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD_BYTES)
    upload_preflight_overhead_bytes: int = env_size_bytes(
        "POINTPOINT_UPLOAD_PREFLIGHT_OVERHEAD_BYTES",
        DEFAULT_UPLOAD_PREFLIGHT_OVERHEAD_BYTES,
        minimum=0,
    )
    upload_chunk_bytes: int = env_size_bytes("POINTPOINT_UPLOAD_CHUNK_BYTES", 32 * MIB)
    pdf_text_max_pages: int = env_int("POINTPOINT_PDF_TEXT_MAX_PAGES", 0)
    pdf_image_max_pages: int = env_int("POINTPOINT_PDF_IMAGE_MAX_PAGES", 120)
    pdf_image_max_records: int = env_int("POINTPOINT_PDF_IMAGE_MAX_RECORDS", 300)
    extract_image_assets: bool = env_bool(
        "POINTPOINT_PDF_IMAGE_ASSETS_ENABLED",
        env_bool("POINTPOINT_EXTRACT_IMAGE_ASSETS", False),
    )
    pdf_image_asset_max_records: int = env_int("POINTPOINT_PDF_IMAGE_ASSET_MAX_RECORDS", 50)
    pdf_image_asset_max_bytes: int = env_size_bytes("POINTPOINT_PDF_IMAGE_ASSET_MAX_BYTES", 64 * MIB)
    api_key: str = os.getenv("POINTPOINT_API_KEY", "")
    llm_base_url: str = os.getenv("POINTPOINT_LLM_BASE_URL", "")
    llm_api_key: str = os.getenv("POINTPOINT_LLM_API_KEY", "")
    llm_model: str = os.getenv("POINTPOINT_LLM_MODEL", "")
    llm_timeout_seconds: int = int(os.getenv("POINTPOINT_LLM_TIMEOUT_SECONDS", "20"))
    codex_local_base_url: str = os.getenv("POINTPOINT_CODEX_LOCAL_BASE_URL", os.getenv("CODEX_LOCAL_BASE_URL", ""))
    codex_local_api_key: str = os.getenv("POINTPOINT_CODEX_LOCAL_API_KEY", "")
    lui_model: str = os.getenv("POINTPOINT_LUI_MODEL", os.getenv("POINTPOINT_VLM_MODEL", "gpt-5.5"))
    lui_reasoning_effort: str = os.getenv(
        "POINTPOINT_LUI_REASONING_EFFORT",
        os.getenv("POINTPOINT_VLM_REASONING_EFFORT", "high"),
    )
    lui_timeout_seconds: int = int(os.getenv("POINTPOINT_LUI_TIMEOUT_SECONDS", os.getenv("POINTPOINT_VLM_TIMEOUT_SECONDS", "90")))
    vlm_model: str = os.getenv("POINTPOINT_VLM_MODEL", "gpt-5.5")
    vlm_reasoning_effort: str = os.getenv("POINTPOINT_VLM_REASONING_EFFORT", "high")
    vlm_timeout_seconds: int = int(os.getenv("POINTPOINT_VLM_TIMEOUT_SECONDS", "90"))
    embedding_enabled: bool = env_bool("POINTPOINT_EMBEDDING_ENABLED", False)
    embedding_batch_size: int = int(os.getenv("POINTPOINT_EMBEDDING_BATCH_SIZE", "24"))
    embedding_text_chars: int = int(os.getenv("POINTPOINT_EMBEDDING_TEXT_CHARS", "1200"))
    embedding_dimensions: int = int(os.getenv("POINTPOINT_EMBEDDING_DIMENSIONS", "0") or "0")

    @property
    def upload_dir(self) -> Path:
        return self.runtime_dir / "uploads"

    @property
    def artifact_dir(self) -> Path:
        return self.runtime_dir / "artifacts"


settings = Settings()
