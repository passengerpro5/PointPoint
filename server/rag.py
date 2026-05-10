"""Hybrid citation RAG pipeline for PointPoint projects."""

from __future__ import annotations

import hashlib
import json
import math
import re
import urllib.error
import urllib.request
from collections import Counter
from typing import Any

from .config import settings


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
    if not settings.llm_base_url or not settings.llm_api_key or not settings.llm_model:
        return None, "not_configured"
    evidence = "\n".join(
        f"[{idx}] {item['book_title']} p.{item['page']} {item['excerpt'][:260]}"
        for idx, item in enumerate(citations, start=1)
    )
    body = {
        "model": settings.llm_model,
        "messages": [
            {
                "role": "system",
                "content": "You answer as a textbook knowledge integration assistant. Use only the provided evidence and cite bracket numbers.",
            },
            {"role": "user", "content": f"Question: {question}\n\nEvidence:\n{evidence}"},
        ],
        "temperature": 0.2,
    }
    endpoint = settings.llm_base_url.rstrip("/") + "/chat/completions"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.llm_api_key}",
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


def answer_question(payload: dict[str, Any], question: str, top_k: int) -> dict[str, Any]:
    ranked = retrieve_and_rerank(payload, question, top_k)
    citations = [
        {
            "chunk_id": item["id"],
            "book_title": item["book_title"],
            "page": item["page"],
            "excerpt": item["excerpt"],
            "score": float(item["rerank_score"]),
            "source_type": item["source_type"],
            "lexical_score": item["lexical_score"],
            "embedding_score": item["embedding_score"],
        }
        for item in ranked
    ]
    answer, llm_status = llm_synthesis(question, citations)
    return {
        "question": question,
        "answer": answer or template_answer(question, citations),
        "citations": citations,
        "graph_hits": graph_hits(payload, question, top_k),
        "pipeline": {
            "retriever": "hybrid_keyword_hashed_embedding",
            "reranker": "lexical_vector_source_quality",
            "llm_synthesis": llm_status,
            "top_k": top_k,
        },
        "safety_note": "RAG 只使用短摘录、原子知识点和图谱 metadata，不返回教材 PDF、图片字节或完整正文；结果不是临床诊疗建议。",
    }
