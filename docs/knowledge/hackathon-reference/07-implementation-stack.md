# 07. Five-Hour Implementation Stack

## Confirmed Local Baseline

- `data/textbook_chunks.jsonl` exists with 5639 chunks.
- Chunk fields: `id`, `book`, `file`, `page`, `chunk_index`, `char_count`, `text`.
- SQLite on this machine supports FTS5 and `bm25()`.
- `pypdf` exists.
- Do not assume `fastapi`, `streamlit`, `fitz`, `faiss`, `chroma`, `lancedb`, or `FlagEmbedding` are installed.

## MVP Stack

1. Retrieval:
   - SQLite FTS5.
   - Prefer `tokenize='trigram'` for Chinese continuous text.
   - Fallback: existing `scripts/search_textbook_chunks.py`.
2. App:
   - Streamlit if available or easy to install.
   - FastAPI + static HTML if Streamlit fails.
3. Generation:
   - Use top 8-12 evidence chunks.
   - Force citations in format `[书名 p.页码]`.
4. UI tabs:
   - 教材问答
   - 机制链
   - 答案审计
   - 概念地图
   - 图文导航
5. Graph:
   - Mermaid for MVP.
   - ReactFlow only if frontend time remains.
6. Page preview:
   - PyMuPDF `page.get_pixmap(dpi=160)` if install succeeds.
   - Otherwise display file + page and evidence snippet only.

## Enhanced Stack

- Hybrid retrieval:
  - BM25 top 40 + embedding top 40 + RRF.
- Embedding:
  - BGE-M3 or Qwen3-Embedding-0.6B.
- Reranker:
  - bge-reranker-base or Qwen3-Reranker-0.6B.
- Vector store:
  - FAISS: lightest for 5639 chunks.
  - LanceDB: embedded persistent local DB.
  - Chroma: simple API but heavier dependency.
  - Qdrant: powerful but service/Docker overhead.
- Graph UI:
  - ReactFlow for polished node/edge maps.
  - Cytoscape only for larger graph analysis.

## Minimal Data Structure

```json
{
  "chunk_id": "347bea9d5e1b5f0f",
  "book": "05_病理学",
  "file": "textbooks/05_病理学.pdf",
  "page": 123,
  "chunk_index": 2,
  "text": "...",
  "section": null,
  "kind": "text",
  "score_bm25": -3.2,
  "score_vec": 0.72
}
```

## Module Interfaces

```python
build_fts(jsonl_path, db_path) -> None
retrieve(query, top_k=12, book=None, mode="bm25") -> list[Evidence]
answer(query, mode="qa|mechanism|figure") -> AnswerWithCitations
audit(text_or_answer) -> list[ClaimAudit]
build_graph(topic) -> {"nodes": [], "edges": [], "mermaid": "..."}
render_page(file, page, dpi=160) -> bytes
```

FastAPI version:

```text
GET  /search?q=&book=&k=
POST /answer {query, mode}
POST /audit {text}
GET  /graph?topic=
GET  /page-image?file=&page=
```

## Risk Replacements

- FTS5 Chinese quality poor:
  - Use trigram tokenizer.
  - Fall back to current keyword search script.
- Embedding/reranker download slow:
  - Skip local embedding.
  - Use LLM relevance grading over BM25 top 30.
- Streamlit unavailable:
  - FastAPI JSON endpoints plus static HTML.
- PyMuPDF unavailable:
  - Use page number and snippet only.
- Next.js/ReactFlow too slow:
  - Mermaid mechanism graph.
- Docling/Marker:
  - Do not use by default.
  - Use only for table/figure/scanned-PDF prompt.
- LangGraph:
  - Do not use for fixed flow.
  - Consider only if live task needs looping query rewrite or many tools.

## Official Docs

- SQLite FTS5: https://www.sqlite.org/fts5.html
- Streamlit: https://docs.streamlit.io/
- FastAPI: https://fastapi.tiangolo.com/tutorial/first-steps/
- Mermaid: https://mermaid.js.org/syntax/flowchart.html
- ReactFlow: https://reactflow.dev/learn/concepts/terms-and-definitions
- PyMuPDF rendering: https://pymupdf.readthedocs.io/en/latest/faq/index.html
- LanceDB: https://docs.lancedb.com/quickstart
- Qdrant: https://qdrant.tech/documentation/overview/
- FAISS: https://github.com/facebookresearch/faiss/wiki/Getting-started
- Qwen3 Embedding: https://qwenlm.github.io/blog/qwen3-embedding/
- BGE reranker: https://bge-model.com/bge/bge_reranker.html

