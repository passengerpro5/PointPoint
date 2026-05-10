"""Optional OpenAI-compatible model calls for PointPoint.

This module is intentionally stdlib-only and opt-in. If the scoped
PointPoint model environment is incomplete, callers get stable
``not_configured`` records and can keep deterministic demo behavior.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


DETERMINISTIC_FALLBACK_MODEL = "deterministic_fallback"
PROVIDER = "openai_compatible"
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_TEACHER_REVIEW_THRESHOLD = 0.72
SUPPORTED_DECISION_ACTIONS = {"merge", "keep", "remove"}


def _first_env(*names: str) -> str:
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


def _safe_int(value: str, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp01(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = default
    return round(min(max(number, 0.0), 1.0), 4)


def _truncate(text: Any, limit: int = 240) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "..."


def parse_jsonish(text: str) -> dict[str, Any] | None:
    """Parse strict JSON first, then the first object embedded in text."""

    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text or "", flags=re.S)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


@dataclass(frozen=True)
class OpenAICompatibleConfig:
    base_url: str
    api_key: str
    judge_model: str
    embedding_model: str
    reranker_model: str
    embedding_dimensions: int = 0
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    reranker_path: str = "/rerank"

    @classmethod
    def from_env(cls) -> "OpenAICompatibleConfig":
        return cls(
            base_url=_first_env(
                "POINTPOINT_MODEL_BASE_URL",
                "POINTPOINT_OPENAI_BASE_URL",
                "POINTPOINT_LLM_BASE_URL",
            ),
            api_key=_first_env(
                "POINTPOINT_MODEL_API_KEY",
                "POINTPOINT_OPENAI_API_KEY",
                "POINTPOINT_LLM_API_KEY",
            ),
            judge_model=_first_env("POINTPOINT_JUDGE_MODEL", "POINTPOINT_LLM_MODEL"),
            embedding_model=_first_env("POINTPOINT_EMBEDDING_MODEL"),
            embedding_dimensions=_safe_int(os.getenv("POINTPOINT_EMBEDDING_DIMENSIONS", ""), 0),
            reranker_model=_first_env("POINTPOINT_RERANKER_MODEL"),
            timeout_seconds=_safe_int(os.getenv("POINTPOINT_MODEL_TIMEOUT_SECONDS", ""), DEFAULT_TIMEOUT_SECONDS),
            reranker_path=os.getenv("POINTPOINT_RERANKER_PATH", "/rerank").strip() or "/rerank",
        )


class OpenAICompatibleClient:
    """Small HTTP client for OpenAI-compatible chat, embedding, and rerank APIs."""

    def __init__(self, config: OpenAICompatibleConfig | None = None):
        self.config = config or OpenAICompatibleConfig.from_env()

    @classmethod
    def from_env(cls) -> "OpenAICompatibleClient":
        return cls(OpenAICompatibleConfig.from_env())

    def capability_status(self, capability: str) -> dict[str, Any]:
        model = {
            "judge": self.config.judge_model,
            "embedding": self.config.embedding_model,
            "reranker": self.config.reranker_model,
        }.get(capability, "")
        missing = []
        if not self.config.base_url:
            missing.append("POINTPOINT_MODEL_BASE_URL")
        if not self.config.api_key:
            missing.append("POINTPOINT_MODEL_API_KEY")
        if not model:
            missing.append(
                {
                    "judge": "POINTPOINT_JUDGE_MODEL",
                    "embedding": "POINTPOINT_EMBEDDING_MODEL",
                    "reranker": "POINTPOINT_RERANKER_MODEL",
                }.get(capability, "POINTPOINT_MODEL")
            )
        if missing:
            return {
                "status": "not_configured",
                "provider": PROVIDER,
                "capability": capability,
                "model": model or DETERMINISTIC_FALLBACK_MODEL,
                "missing": missing,
            }
        return {
            "status": "configured",
            "provider": PROVIDER,
            "capability": capability,
            "model": model,
            "base_url": self.config.base_url,
            **({"dimensions": self.config.embedding_dimensions} if capability == "embedding" and self.config.embedding_dimensions else {}),
        }

    def _endpoint(self, path: str) -> str:
        base = self.config.base_url.rstrip("/")
        if path.startswith("/"):
            return f"{base}{path}"
        return f"{base}/{path}"

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            self._endpoint(path),
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                return {
                    "status": "succeeded",
                    "http_status": response.status,
                    "body": json.loads(response.read().decode("utf-8")),
                }
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", "ignore")[:1000]
            except Exception:  # noqa: BLE001 - preserve original HTTP error when body read fails.
                detail = str(exc)
            return {
                "status": "failed",
                "provider": PROVIDER,
                "error": f"HTTPError {exc.code}: {detail}",
            }
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return {
                "status": "failed",
                "provider": PROVIDER,
                "error": f"{type(exc).__name__}: {exc}",
            }

    def chat_json(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.0,
        max_tokens: int | None = 700,
    ) -> dict[str, Any]:
        status = self.capability_status("judge")
        if status["status"] != "configured":
            return status
        body: dict[str, Any] = {
            "model": self.config.judge_model,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        result = self._post_json("/chat/completions", body)
        if result["status"] != "succeeded":
            result["model"] = self.config.judge_model
            return result
        response = result["body"]
        content = extract_chat_content(response)
        parsed = parse_jsonish(content)
        if parsed is None:
            return {
                "status": "invalid_response",
                "provider": PROVIDER,
                "model": self.config.judge_model,
                "raw_text": content[:2000],
            }
        return {
            "status": "succeeded",
            "provider": PROVIDER,
            "model": self.config.judge_model,
            "json": parsed,
            "raw_text": content[:2000],
        }

    def embed_texts(self, texts: list[str], *, dimensions: int | None = None) -> dict[str, Any]:
        status = self.capability_status("embedding")
        if status["status"] != "configured":
            return status
        body: dict[str, Any] = {
            "model": self.config.embedding_model,
            "input": texts,
        }
        requested_dimensions = dimensions if dimensions is not None else self.config.embedding_dimensions
        if requested_dimensions and requested_dimensions > 0:
            body["dimensions"] = requested_dimensions
        result = self._post_json(
            "/embeddings",
            body,
        )
        if result["status"] != "succeeded":
            result["model"] = self.config.embedding_model
            return result
        data = result["body"].get("data", [])
        indexed = [item for item in data if isinstance(item, dict)]
        indexed.sort(key=lambda item: int(item.get("index", len(indexed))))
        embeddings = [item.get("embedding") for item in indexed]
        return {
            "status": "succeeded",
            "provider": PROVIDER,
            "model": self.config.embedding_model,
            **({"dimensions": requested_dimensions} if requested_dimensions else {}),
            "embeddings": embeddings,
        }

    def rerank(self, query: str, documents: list[str], top_n: int = 8) -> dict[str, Any]:
        status = self.capability_status("reranker")
        if status["status"] != "configured":
            return status
        result = self._post_json(
            self.config.reranker_path,
            {
                "model": self.config.reranker_model,
                "query": query,
                "documents": documents,
                "top_n": top_n,
            },
        )
        if result["status"] != "succeeded":
            result["model"] = self.config.reranker_model
            return result
        return {
            "status": "succeeded",
            "provider": PROVIDER,
            "model": self.config.reranker_model,
            "results": normalize_rerank_results(result["body"]),
        }


def extract_chat_content(response: dict[str, Any]) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"].strip()
    choices = response.get("choices") or []
    if choices and isinstance(choices[0], dict):
        content = choices[0].get("message", {}).get("content")
        if isinstance(content, str):
            return content.strip()
    pieces: list[str] = []
    for item in response.get("output", []) or []:
        for content in item.get("content", []) or []:
            text = content.get("text") or content.get("output_text")
            if isinstance(text, str):
                pieces.append(text)
    return "\n".join(pieces).strip()


def normalize_rerank_results(body: dict[str, Any]) -> list[dict[str, Any]]:
    raw_results = body.get("results") or body.get("data") or body.get("rankings") or []
    normalized: list[dict[str, Any]] = []
    for fallback_index, item in enumerate(raw_results):
        if not isinstance(item, dict):
            continue
        index = item.get("index", item.get("document_index", fallback_index))
        score = item.get("relevance_score", item.get("score", item.get("similarity", 0.0)))
        normalized.append(
            {
                "index": int(index),
                "score": _clamp01(score),
                "document": item.get("document"),
            }
        )
    normalized.sort(key=lambda item: (-item["score"], item["index"]))
    return normalized


def evidence_ids_for_decision(decision: dict[str, Any]) -> list[str]:
    support = decision.get("source_support") or {}
    ids = [str(item) for item in support.get("source_chunk_ids", []) if item]
    ids.extend(str(item) for item in support.get("evidence_ids", []) if item)
    for evidence in support.get("evidence", []) or []:
        if not isinstance(evidence, dict):
            continue
        chunk_id = evidence.get("chunkId") or evidence.get("id") or evidence.get("chunk_id")
        if chunk_id:
            ids.append(str(chunk_id))
    seen: set[str] = set()
    output: list[str] = []
    for item in ids:
        if item not in seen:
            seen.add(item)
            output.append(item)
    return output


def evidence_items_for_prompt(decision: dict[str, Any], limit: int = 6) -> list[dict[str, Any]]:
    support = decision.get("source_support") or {}
    items: list[dict[str, Any]] = []
    for evidence in support.get("evidence", []) or []:
        if not isinstance(evidence, dict):
            continue
        items.append(
            {
                "id": evidence.get("chunkId") or evidence.get("id") or evidence.get("chunk_id"),
                "book": evidence.get("bookTitle") or evidence.get("book_title"),
                "page": evidence.get("page"),
                "excerpt": _truncate(evidence.get("excerpt"), 220),
                "keywords": evidence.get("keywords", [])[:5] if isinstance(evidence.get("keywords"), list) else [],
            }
        )
        if len(items) >= limit:
            break
    return items


def minimal_decision_context(decision: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": decision.get("id"),
        "action": decision.get("action") or decision.get("type"),
        "resultNodeId": decision.get("resultNodeId"),
        "affectedNodeIds": decision.get("affectedNodeIds", [])[:12],
        "sourceBookIds": decision.get("sourceBookIds", []),
        "reason": _truncate(decision.get("reason"), 500),
        "confidence": _clamp01(decision.get("confidence")),
        "semantic_relation": decision.get("semantic_relation"),
        "teaching_risk": decision.get("teaching_risk") or {},
        "counter_evidence": decision.get("counter_evidence", [])[:4],
        "evidence": evidence_items_for_prompt(decision),
    }


def deterministic_decision_record(
    decision: dict[str, Any],
    *,
    status: str = "not_configured",
    model: str = DETERMINISTIC_FALLBACK_MODEL,
    model_status: dict[str, Any] | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    action = str(decision.get("action") or decision.get("type") or "unknown")
    confidence = _clamp01(decision.get("confidence"), 0.0)
    proof = decision.get("decision_proof") or {}
    thresholds = proof.get("thresholds") or {}
    teacher_threshold = _clamp01(thresholds.get("teacher_review"), DEFAULT_TEACHER_REVIEW_THRESHOLD)
    evidence_ids = evidence_ids_for_decision(decision)
    evidence = evidence_items_for_prompt(decision)
    teaching_risk = decision.get("teaching_risk") or {}
    required_review = bool(teaching_risk.get("requires_teacher_review"))
    required_review = required_review or confidence < teacher_threshold or not evidence_ids
    required_review = required_review or action not in SUPPORTED_DECISION_ACTIONS
    verdict = "needs_teacher_review" if required_review else "accept"
    checks = {
        "supported_action": action in SUPPORTED_DECISION_ACTIONS,
        "has_evidence": bool(evidence_ids),
        "confidence_at_or_above_teacher_threshold": confidence >= teacher_threshold,
        "teacher_review_threshold": teacher_threshold,
    }
    record = {
        "decision_id": decision.get("id"),
        "status": status,
        "model": model,
        "confidence": confidence,
        "verdict": verdict,
        "required_teacher_review": required_review,
        "evidence": evidence,
        "evidence_ids": evidence_ids,
        "model_status": model_status
        or {
            "status": status,
            "provider": PROVIDER,
            "capability": "judge",
            "model": model,
        },
        "deterministic_fallback": True,
        "action": action,
        "result_node_id": decision.get("resultNodeId"),
        "checks": checks,
        "contract": "pointpoint.decision_judge.v2",
    }
    if error:
        record["error"] = error
    return record


JUDGE_SYSTEM_PROMPT = (
    "You are PointPoint's decision judge. Return JSON only with keys: "
    "verdict, confidence, required_teacher_review, evidence, evidence_ids, rationale. "
    "Use only the provided decision and evidence. Do not make clinical advice."
)


def judge_decision_with_model(
    decision: dict[str, Any],
    client: OpenAICompatibleClient | None = None,
) -> dict[str, Any]:
    client = client or OpenAICompatibleClient.from_env()
    model_status = client.capability_status("judge")
    if model_status["status"] != "configured":
        return deterministic_decision_record(
            decision,
            status="not_configured",
            model=DETERMINISTIC_FALLBACK_MODEL,
            model_status=model_status,
        )
    context = minimal_decision_context(decision)
    result = client.chat_json(
        [
            {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
        ]
    )
    if result["status"] != "succeeded":
        return deterministic_decision_record(
            decision,
            status=result["status"],
            model=DETERMINISTIC_FALLBACK_MODEL,
            model_status=model_status,
            error=result.get("error") or result.get("raw_text"),
        )
    parsed = result["json"]
    fallback = deterministic_decision_record(decision, status="succeeded", model=result["model"])
    evidence_ids = parsed.get("evidence_ids")
    if not isinstance(evidence_ids, list):
        evidence_ids = fallback["evidence_ids"]
    required_review = parsed.get("required_teacher_review", fallback["required_teacher_review"])
    parsed_evidence = parsed.get("evidence")
    if not isinstance(parsed_evidence, list):
        parsed_evidence = fallback["evidence"]
    return {
        "decision_id": decision.get("id"),
        "status": "succeeded",
        "model": result["model"],
        "confidence": _clamp01(parsed.get("confidence"), fallback["confidence"]),
        "verdict": str(parsed.get("verdict") or fallback["verdict"]),
        "required_teacher_review": bool(required_review),
        "evidence": [item for item in parsed_evidence if isinstance(item, dict)][:8],
        "evidence_ids": [str(item) for item in evidence_ids if item],
        "model_status": {**model_status, "status": "succeeded", "model": result["model"]},
        "deterministic_fallback": False,
        "action": decision.get("action") or decision.get("type"),
        "result_node_id": decision.get("resultNodeId"),
        "rationale": _truncate(parsed.get("rationale"), 800),
        "contract": "pointpoint.decision_judge.v2",
    }
