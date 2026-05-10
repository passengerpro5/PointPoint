# Product Memory

Purpose: keep concise continuity notes for this role.

## Current Focus

- Official prompt is released. Current product direction is 指指点点 PointPoint: multi-textbook knowledge graph construction, semantic deduplication/compression, citation RAG, teacher-feedback dialogue, and report generation.
- A production-shaped local API service now exists and should be treated as the baseline product artifact for demo refinement.
- Product framing: a generic product that can accept arbitrary textbooks and generate knowledge graphs. The first test case uses only `局部解剖学` and `病理学`; do not frame the product as only parsing these books.

## Useful Context

- Baseline research note: `docs/research/hackathon-topic-forecast-2026-05-09.md`.
- Deepest current topic-space note: `docs/research/hackathon-topic-space-v5-beyond-quiz-2026-05-09.md`, which supersedes V4's ordinary self-test emphasis while preserving the textbook-test-material infrastructure forecast.
- Highest-probability prompt families:体检/检验报告行动卡、出院/诊后随访、预问诊/分诊/医生摘要、慢病/老年家庭健康管理、健康科普/医学教育 tutor、临床试验招募匹配、医疗文书质控、患者用药指导、医学科研证据 agent。
- Revised strongest prompt families:机制链推理 agent、从正常到异常的跨学科桥梁、教材可信性审计/幻觉防火墙、跨教材知识图谱、图文教材导航、病原体/感染病学习工作台、表格/分类体系重建、学生笔记修复、医学误区雷达。
- Official prompt requires: multi-format textbook parsing, per-book knowledge graphs, interactive graph visualization, cross-textbook merge/keep/remove decisions, <=30% compression stats, citation-grounded RAG, Agent architecture docs, teacher multi-round dialogue to revise decisions, Web UI, integration report, and developer docs.
- Local assets: multiple medical PDFs are in `textbooks/` as development material. The first P0 test case is restricted by `--include-books 局部解剖学,病理学`. Full local chunks are in ignored `data/textbook_chunks.jsonl`; manifest is `data/textbook_manifest.json`; scripts are `scripts/extract_textbook_chunks.py`, `scripts/extract_textbook_images.py`, and `scripts/search_textbook_chunks.py`.
- P0 MVP assets: `scripts/build_pointpoint_demo.py`, `web/data/pointpoint_demo.json`, `web/index.html`, `web/styles.css`, `web/app.js`, README, `docs/需求分析.md`, `docs/系统设计.md`, `docs/Agent 架构说明.md`, and `report/整合报告.md`.
- Backend assets: `server/main.py`, `server/services.py`, `server/db.py`, `server/config.py`, `server/schemas.py`, `server/rag.py`, `requirements.txt`, `Dockerfile`, `render.yaml`, `railway.json`, `fly.toml`, and `docs/deployment-runbook.md`. The API supports projects, upload, background graph-generation tasks, SQLite persistence, public read-only default demo, per-user project scoping, API-backed hybrid retrieval/rerank RAG, optional LLM synthesis, and persisted teacher feedback.
- Event constraints from public/user brief: 5-hour solo build, live prompt, deployed runnable product, 0 pitch, AI tools allowed, first season AI x 大健康, Education Ministry-facing showcase next day.
- Product stance: avoid "AI doctor"; frame as workflow, education, follow-up, evidence extraction, safety checking, or research assistant with sources and guardrails.
- Architecture scout note: `docs/research/pdf-rag-agent-architecture-scout-2026-05-10.md` recommends borrowing RAG-Anything/LightRAG/RAGFlow/LangGraph/LlamaIndex/Haystack ideas without wholesale framework lock-in. MVP should be PDF cache + hybrid retrieval/rerank + evidence-grounded answer + claim audit + mechanism/concept/figure modes.
- Local reference KB: `docs/knowledge/hackathon-reference/README.md` plus `source-registry.jsonl` and topic docs. It consolidates comparable hackathon winners, Chinese/Asian cases, market products, RAG/GraphRAG architectures, evaluation/safety benchmarks, judging/demo strategy, and 5-hour stack.
- Product boundary: this is not a generic medical QA assistant and not a fixed parser for the local PDFs. It is a generic textbook-to-knowledge-graph product; current medical books are only a local validation corpus.
- Granularity requirement: the graph must represent atomic knowledge-point candidates and every extracted PDF image XObject. Current payload uses metadata-only image figure nodes and does not export image bytes.
- Current two-book payload stats: 2 books, 17,234 atomic knowledge-point candidates, 6,364 image figure metadata nodes, 13,354 atomic edges, 31 integration decisions, and 0.12% graph compression ratio against the <=30% target.
- Competitor/opportunity scan: `docs/research/coursegraph-competitor-best-practices-opportunity-scan-2026-05-10.md`. Key conclusion: PointPoint should not be another PDF chat/tutor; its differentiated surface is an editable cross-textbook integration decision workbench with citations, compression stats, teacher feedback, and report output. Strong opportunity shapes include textbook NotebookLM, textbook Elicit/PRISMA, graph merge PR, 30% teaching-compression gatekeeper, synonym/conflict radar, prerequisite-chain break detector, and misconception repair against textbook evidence.
- Graph UI direction: use AntV G6 v5 as the core graph workbench, not a bespoke SVG sketch. The graph should emphasize readable merge/keep/remove decisions, citations, compression stats, and teacher feedback over decorative 3D effects.
- Current UI stance: product-tour/onboarding overlays are intentionally removed until the core upload, graph, RAG, review, and teacher-feedback functions feel real. Do not re-add guided walkthroughs before those flows are polished.
- Ideal architecture direction: if the user asks for the "perfect" or no-time/no-compute-limit architecture, use `docs/research/pointpoint-ideal-production-architecture-2026-05-10.md` as the north-star. It reframes PointPoint as a textbook knowledge compilation system with parser ensemble, canonical content store, multi-modal retrieval, evidence graph + teaching graph, durable workflows, constraint-optimization compression, teacher approval gates, evaluation, observability, and version rollback.

## Blockers

- None.

## Next Proposed Action

- Use the production API service plus public-safe demo payload for demo/submission packaging first. Refinements should strengthen auth/deploy readiness, graph clarity, and alignment quality without moving away from the generic PointPoint product thesis.

## Evidence Links

- See `docs/ops/evidence-index.md`.
