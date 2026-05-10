"""Codex-local VLM bridge for private textbook image assets."""

from __future__ import annotations

import base64
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .config import settings


DEFAULT_PROMPT = """Analyze this textbook figure for a knowledge-graph product.
Return compact JSON only, with these keys:
- ocr_text: visible text if any, otherwise empty string
- semantic_summary: one sentence summary of the figure
- visual_elements: short list of visible objects, labels, or structures
- teaching_points: short list of knowledge points useful for teaching
- suggested_graph_links: short list of concept labels this figure should connect to
- confidence: number between 0 and 1
Do not provide medical diagnosis or treatment advice."""


def configured() -> bool:
    return bool(settings.codex_local_base_url)


def responses_endpoint() -> str:
    base = settings.codex_local_base_url.rstrip("/")
    if base.endswith("/responses"):
        return base
    return f"{base}/responses"


def data_url(path: Path, media_type: str) -> str:
    raw = path.read_bytes()
    encoded = base64.b64encode(raw).decode("ascii")
    return f"data:{media_type};base64,{encoded}"


def extract_text(response: dict[str, Any]) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"].strip()
    pieces: list[str] = []
    for item in response.get("output", []) or []:
        for content in item.get("content", []) or []:
            text = content.get("text") or content.get("output_text")
            if isinstance(text, str):
                pieces.append(text)
    if pieces:
        return "\n".join(pieces).strip()
    choice = (response.get("choices") or [{}])[0]
    message = choice.get("message", {}) if isinstance(choice, dict) else {}
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    return ""


def parse_jsonish(text: str) -> dict[str, Any] | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, flags=re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def analyze_image_with_codex_local(path: Path, media_type: str, prompt: str | None = None) -> dict[str, Any]:
    if not configured():
        return {
            "vlm_status": "not_configured",
            "vlm_provider": "codex_local",
            "vlm_model": settings.vlm_model,
            "vlm_reasoning_effort": settings.vlm_reasoning_effort,
            "error": "POINTPOINT_CODEX_LOCAL_BASE_URL is not set",
        }

    payload = {
        "model": settings.vlm_model,
        "reasoning": {"effort": settings.vlm_reasoning_effort},
        "input": [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt or DEFAULT_PROMPT},
                    {"type": "input_image", "image_url": data_url(path, media_type)},
                ],
            }
        ],
    }
    headers = {"Content-Type": "application/json"}
    if settings.codex_local_api_key:
        headers["Authorization"] = f"Bearer {settings.codex_local_api_key}"
    request = urllib.request.Request(
        responses_endpoint(),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=settings.vlm_timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {
            "vlm_status": "failed",
            "vlm_provider": "codex_local",
            "vlm_model": settings.vlm_model,
            "vlm_reasoning_effort": settings.vlm_reasoning_effort,
            "error": f"{type(exc).__name__}: {exc}",
        }

    text = extract_text(body)
    parsed = parse_jsonish(text) or {}
    return {
        "vlm_status": "succeeded",
        "vlm_provider": "codex_local",
        "vlm_model": settings.vlm_model,
        "vlm_reasoning_effort": settings.vlm_reasoning_effort,
        "ocr_text": str(parsed.get("ocr_text", "")),
        "semantic_summary": str(parsed.get("semantic_summary", text[:1000] if text else "")),
        "visual_elements": parsed.get("visual_elements", []),
        "teaching_points": parsed.get("teaching_points", []),
        "suggested_graph_links": parsed.get("suggested_graph_links", []),
        "confidence": parsed.get("confidence"),
        "raw_response_text": text[:4000],
    }
