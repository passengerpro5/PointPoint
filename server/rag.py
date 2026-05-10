"""Hybrid citation RAG pipeline for PointPoint projects."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

from .config import settings
from .retrieval import retrieve_evidence


TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2,6}|[A-Za-z][A-Za-z0-9_+-]{2,}")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text or "") if len(token.strip()) >= 2]


def hashed_embedding(text: str, dims: int = 96) -> list[float]:
    vec = [0.0] * dims
    for token, count in Counter(tokenize(text)).items():
        digest = hashlib.sha1(token.encode("utf-8", "ignore")).digest()
        index = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[index] += sign * (1.0 + math.log1p(count))
    norm = math.sqrt(sum(value * value for value in vec)) or 1.0
    return [value / norm for value in vec]


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def payload_documents(payload: dict[str, Any]) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for chunk in payload.get("chunks", []):
        text = " ".join(
            [
                chunk.get("bookTitle", ""),
                chunk.get("chapter", ""),
                chunk.get("excerpt", ""),
                " ".join(chunk.get("keywords", [])),
            ]
        ).strip()
        if text:
            docs.append(
                {
                    "id": chunk.get("id") or f"chunk-{len(docs) + 1}",
                    "source_type": "chunk",
                    "book_title": chunk.get("bookTitle") or chunk.get("book") or "",
                    "page": int(chunk.get("page") or 0),
                    "excerpt": chunk.get("excerpt", ""),
                    "keywords": chunk.get("keywords", []),
                    "text": text,
                }
            )
    for point in payload.get("atomic", {}).get("knowledgePoints", [])[:2000]:
        text = " ".join(
            [
                point.get("bookTitle", ""),
                point.get("chapter", ""),
                point.get("text", ""),
                point.get("excerpt", ""),
            ]
        ).strip()
        if text:
            docs.append(
                {
                    "id": point.get("id") or f"kp-{len(docs) + 1}",
                    "source_type": "atomic_knowledge_point",
                    "book_title": point.get("bookTitle") or point.get("book") or "",
                    "page": int(point.get("page") or 0),
                    "excerpt": point.get("text") or point.get("excerpt") or "",
                    "keywords": [],
                    "text": text,
                }
            )
    return docs


def lexical_score(query_tokens: list[str], document: dict[str, Any]) -> float:
    counts = Counter(tokenize(document["text"]))
    if not counts:
        return 0.0
    score = 0.0
    for token in query_tokens:
        tf = counts.get(token, 0)
        if tf:
            score += 1.0 + math.log1p(tf)
        for keyword in document.get("keywords", []):
            if keyword and (keyword in token or token in keyword.lower()):
                score += 1.5
    return score


def retrieve_and_rerank(payload: dict[str, Any], question: str, top_k: int) -> list[dict[str, Any]]:
    documents = payload_documents(payload)
    query_tokens = tokenize(question)
    query_vec = hashed_embedding(question)
    candidates = []
    for document in documents:
        lex = lexical_score(query_tokens, document)
        vec = max(0.0, cosine(query_vec, hashed_embedding(document["text"])))
        source_quality = 0.2 if document["source_type"] == "chunk" else 0.1
        page_quality = 0.1 if document.get("page") else 0.0
        score = (lex * 0.58) + (vec * 2.4) + source_quality + page_quality
        if score > 0:
            item = dict(document)
            item["lexical_score"] = round(lex, 4)
            item["embedding_score"] = round(vec, 4)
            item["rerank_score"] = round(score, 4)
            candidates.append(item)
    candidates.sort(key=lambda item: (-item["rerank_score"], item["book_title"], item["page"], item["id"]))
    return candidates[:top_k]


def llm_synthesis(question: str, citations: list[dict[str, Any]]) -> tuple[str | None, str]:
    base_url = (
        settings.llm_base_url
        or os.getenv("POINTPOINT_MODEL_BASE_URL", "")
        or os.getenv("POINTPOINT_OPENAI_BASE_URL", "")
    ).strip()
    api_key = (
        settings.llm_api_key
        or os.getenv("POINTPOINT_MODEL_API_KEY", "")
        or os.getenv("POINTPOINT_OPENAI_API_KEY", "")
    ).strip()
    model = (
        os.getenv("POINTPOINT_SYNTHESIS_MODEL", "")
        or settings.llm_model
        or os.getenv("POINTPOINT_LLM_MODEL", "")
        or os.getenv("POINTPOINT_JUDGE_MODEL", "")
    ).strip()
    if not base_url or not api_key or not model:
        return None, "not_configured"
    evidence = "\n".join(
        f"[{idx}] {item['book_title']} p.{item['page']} {item['excerpt'][:260]}"
        for idx, item in enumerate(citations, start=1)
    )
    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You answer as a textbook knowledge integration assistant. Use only the provided evidence and cite bracket numbers.",
            },
            {"role": "user", "content": f"Question: {question}\n\nEvidence:\n{evidence}"},
        ],
        "temperature": 0.2,
    }
    endpoint = base_url.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.llm_timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
        content = payload.get("choices", [{}])[0].get("message", {}).get("content")
        return (content.strip() if content else None), "ok" if content else "empty_response"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as exc:
        return None, f"error:{type(exc).__name__}"


def codex_responses_endpoint() -> str:
    base = settings.codex_local_base_url.rstrip("/")
    if base.endswith("/responses"):
        return base
    return f"{base}/responses"


def extract_response_text(response: dict[str, Any]) -> str:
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
    return content.strip() if isinstance(content, str) else ""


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


def codex_lui_synthesis(
    question: str,
    citations: list[dict[str, Any]],
    actions: list[dict[str, Any]],
) -> tuple[str | None, str, list[dict[str, Any]], list[str]]:
    if not settings.codex_local_base_url:
        return None, "not_configured", [], []

    evidence = "\n".join(
        f"[{idx}] 《{item['book_title']}》p.{item['page']} chunk={item['chunk_id']} {item['excerpt'][:260]}"
        for idx, item in enumerate(citations[:8], start=1)
    )
    node_context = "\n".join(
        f"- node_id={item['node_id']} label={item['label']} status={item.get('status', '')} reason={item.get('reason', '')}"
        for item in actions[:8]
    )
    prompt = f"""你是 PointPoint 的 LUI 对话系统，临时由 Codex 提供的 GPT-5.5 high 驱动。
只允许使用下方知识库证据和候选图谱节点回答，不要编造教材外事实，不要给临床诊断或治疗建议。
你需要完成两件事：
1. 用中文回答用户问题，必要时引用《教材》p.页码。
2. 从候选节点里选择应该自动调度到画布上的节点，返回 node_id。

请只返回 JSON：
{{
  "answer": "面向教师/学生的简洁回答",
  "node_actions": [{{"node_id": "候选节点 id", "reason": "为什么要调度这个节点"}}],
  "followups": ["可选追问"]
}}

用户问题：
{question}

知识库证据：
{evidence or "无可用证据"}

候选图谱节点：
{node_context or "无候选节点"}"""
    body = {
        "model": settings.lui_model,
        "reasoning": {"effort": settings.lui_reasoning_effort},
        "input": [
            {
                "role": "user",
                "content": [{"type": "input_text", "text": prompt}],
            }
        ],
    }
    headers = {"Content-Type": "application/json"}
    if settings.codex_local_api_key:
        headers["Authorization"] = f"Bearer {settings.codex_local_api_key}"
    request = urllib.request.Request(
        codex_responses_endpoint(),
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.lui_timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return None, f"error:{type(exc).__name__}", [], []

    text = extract_response_text(payload)
    parsed = parse_jsonish(text) or {}
    answer = parsed.get("answer") if isinstance(parsed, dict) else None
    node_actions = parsed.get("node_actions") if isinstance(parsed, dict) else []
    followups = parsed.get("followups") if isinstance(parsed, dict) else []
    if not isinstance(answer, str) or not answer.strip():
        answer = text if text else None
    if not isinstance(node_actions, list):
        node_actions = []
    if not isinstance(followups, list):
        followups = []
    return (
        answer.strip() if isinstance(answer, str) and answer.strip() else None,
        "ok" if answer else "empty_response",
        [item for item in node_actions if isinstance(item, dict)],
        [str(item) for item in followups[:3]],
    )


def template_answer(question: str, citations: list[dict[str, Any]]) -> str:
    if not citations:
        return "当前项目没有可检索的公开短摘录，请先上传教材并生成图谱。"
    lead = citations[0]
    return (
        f"根据服务端 hybrid RAG 检索，最相关证据来自《{lead['book_title']}》第 {lead['page']} 页。"
        "当前回答只基于项目中的短摘录、原子知识点和图谱 metadata；建议把 citation 当作教材定位线索，再回到原文复核。"
    )


def graph_hits(payload: dict[str, Any], question: str, top_k: int) -> list[dict[str, Any]]:
    query_tokens = set(tokenize(question))
    hits = []
    for node in payload.get("graph", {}).get("nodes", []):
        text = " ".join([node.get("label", ""), node.get("excerpt", ""), " ".join(node.get("bookTitles", []))])
        score = len(query_tokens & set(tokenize(text)))
        if node.get("label") and node["label"] in question:
            score += 4
        if score > 0:
            hits.append(
                {
                    "id": node.get("id"),
                    "label": node.get("label"),
                    "status": node.get("status"),
                    "score": score,
                    "sourceChunkIds": node.get("sourceChunkIds", []),
                }
            )
    hits.sort(key=lambda item: -item["score"])
    return hits[:top_k]


def graph_actions(
    payload: dict[str, Any],
    question: str,
    citations: list[dict[str, Any]],
    hits: list[dict[str, Any]],
    limit: int = 4,
) -> list[dict[str, Any]]:
    chunk_ids = {str(item.get("chunk_id") or "") for item in citations}
    hit_scores = {str(item.get("id")): float(item.get("score") or 0) for item in hits}
    candidates: list[dict[str, Any]] = []
    for node in payload.get("graph", {}).get("nodes", []):
        node_id = str(node.get("id") or "")
        if not node_id:
            continue
        source_ids = {str(item) for item in node.get("sourceChunkIds", [])}
        overlap = len(chunk_ids & source_ids)
        score = hit_scores.get(node_id, 0.0) + overlap * 3.0
        label = str(node.get("label") or "")
        if label and label in question:
            score += 5.0
        if score <= 0:
            continue
        reason_parts = []
        if overlap:
            reason_parts.append(f"命中 {overlap} 条引用证据")
        if hit_scores.get(node_id, 0.0):
            reason_parts.append("问题文本匹配节点")
        candidates.append(
            {
                "type": "focus_node",
                "node_id": node_id,
                "label": label,
                "status": node.get("status", ""),
                "score": round(score, 4),
                "reason": "，".join(reason_parts) or "与当前问题相关",
            }
        )
    candidates.sort(key=lambda item: (-item["score"], item["label"]))
    return candidates[:limit]


def merge_model_actions(
    deterministic: list[dict[str, Any]],
    model_actions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_id = {item["node_id"]: dict(item) for item in deterministic if item.get("node_id")}
    ordered: list[dict[str, Any]] = []
    for item in model_actions:
        node_id = str(item.get("node_id") or item.get("id") or "")
        if not node_id or node_id not in by_id:
            continue
        merged = dict(by_id[node_id])
        if item.get("reason"):
            merged["reason"] = str(item["reason"])
        ordered.append(merged)
    seen = {item["node_id"] for item in ordered}
    ordered.extend(item for item in deterministic if item["node_id"] not in seen)
    return ordered


def answer_question(
    payload: dict[str, Any],
    question: str,
    top_k: int,
    index_path: str | None = None,
    alias_path: str | None = None,
    synthesize: bool = True,
) -> dict[str, Any]:
    ranked, retrieval_pipeline = retrieve_evidence(
        payload,
        question,
        top_k,
        Path(index_path) if index_path else None,
        Path(alias_path) if alias_path else None,
    )
    citations = [
        {
            "chunk_id": item["id"],
            "book_title": item["book_title"],
            "chapter": item.get("chapter", ""),
            "page": item["page"],
            "excerpt": item["excerpt"],
            "score": float(item["score"]),
            "source_type": item["source_type"],
            "reason": item.get("reason", "retrieval"),
            "source_scores": item.get("source_scores", {}),
            "chunk_contract": {
                "schema_version": retrieval_pipeline.get("chunk_contract", {}).get("schema_version"),
                "content_type": item.get("content_type", "body"),
                "noise_score": item.get("noise_score", 0.0),
                "char_count": item.get("char_count", len(item.get("excerpt", ""))),
                "token_count": item.get("token_count", 0),
            },
        }
        for item in ranked
    ]
    answer, llm_status = llm_synthesis(question, citations) if synthesize else (None, "skipped_for_lui")
    retrieval_pipeline["llm_synthesis"] = llm_status
    return {
        "question": question,
        "answer": answer or template_answer(question, citations),
        "citations": citations,
        "graph_hits": graph_hits(payload, question, top_k),
        "pipeline": retrieval_pipeline,
        "safety_note": "RAG 只使用短摘录、原子知识点和图谱 metadata，不返回教材 PDF、图片字节或完整正文；结果不是临床诊疗建议。",
    }


def answer_lui_question(
    payload: dict[str, Any],
    question: str,
    top_k: int,
    index_path: str | None = None,
    alias_path: str | None = None,
) -> dict[str, Any]:
    result = answer_question(payload, question, top_k, index_path, alias_path, synthesize=False)
    deterministic_actions = graph_actions(payload, question, result["citations"], result["graph_hits"], limit=4)
    model_answer, model_status, model_actions, followups = codex_lui_synthesis(
        question,
        result["citations"],
        deterministic_actions,
    )
    result["answer"] = model_answer or template_answer(question, result["citations"])
    result["actions"] = merge_model_actions(deterministic_actions, model_actions)
    result["followups"] = followups
    result["lui"] = {
        "provider": "codex_local",
        "model": settings.lui_model,
        "reasoning_effort": settings.lui_reasoning_effort,
        "status": model_status,
    }
    result["pipeline"]["lui_provider"] = "codex_local"
    result["pipeline"]["lui_model"] = settings.lui_model
    result["pipeline"]["lui_reasoning_effort"] = settings.lui_reasoning_effort
    result["pipeline"]["lui_synthesis"] = model_status
    return result
