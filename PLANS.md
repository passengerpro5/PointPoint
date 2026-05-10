# Project Plan

Project: 浙大极速黑客松
Stage: P0 Submission Stabilization
Last updated: 2026-05-10

## Goal

Build a generic textbook-to-knowledge-graph product for the released 2026-05-10 Zhejiang University AI full-stack hackathon prompt. The first local test case is limited to two books: `局部解剖学` and `病理学`.

## Scope

- In scope: repo-local memory protocol, current plan, state, decisions, risks, evidence, handoffs, role memory, and local procedural memory skills.
- In scope for the current hackathon: official prompt analysis, multi-textbook parsing, upload API, task queue, SQLite persistence, multi-user project scoping, knowledge graph construction, cross-textbook integration/compression, citation RAG, teacher feedback dialogue, Web UI, deployment, and required docs/reports.
- Out of scope: external MCP memory, managed vector databases, cloud sync, automations, and CI unless separately requested.
- Out of scope: handling real patient data, giving clinical diagnosis/treatment advice, or optimizing for pre-prompt guesses that conflict with the official task.

## Acceptance Criteria

- [x] The memory protocol is present in `AGENTS.md`.
- [x] Verification evidence is recorded in `docs/ops/evidence-index.md`.
- [x] Unresolved risks are recorded in `docs/ops/risk-register.md`.
- [x] Repo-local memory skills exist under `.agents/skills/`.

## Current Steps

1. Use `docs/research/official-prompt-analysis-2026-05-10.md` and `docs/research/second-half-development-plan-2026-05-10.md` as the current prompt and execution baseline.
2. Build 指指点点 PointPoint, not a generic medical QA assistant.
3. Treat the product as general: any supported textbook set can be uploaded or placed in `textbooks/` and filtered with `--include-books`; the current test case is not the product boundary.
4. Keep `scripts/extract_textbook_chunks.py`, `scripts/extract_textbook_images.py`, `scripts/build_retrieval_index.py`, `scripts/export_canonical_content.py`, `scripts/search_textbook_chunks.py`, `scripts/search_hackathon_reference.py`, local `data/textbook_chunks.jsonl`, local `data/textbook_images.jsonl`, and local `data/retrieval_index.sqlite` ready as private implementation assets, but keep full-text/image/retrieval inventories out of public GitHub.
5. Current generated private demo payload uses `--include-books 局部解剖学,病理学`; it contains 2 books, 17,234 atomic knowledge points, 6,364 image metadata nodes, 31 graph decisions, enriched decision proof fields, and an AntV G6 front-end.
6. Production API service now exists under `server/`: FastAPI serves `/api/*` plus `web/`, supports projects, multipart/raw/chunked uploads, background graph-generation tasks, SQLite persistence, FTS5/alias/RRF-backed citation RAG, project-level retrieval artifacts, project-level section-summary tree artifacts, teacher feedback persistence, public read-only demo, and basic per-user project isolation. Upload accept-and-store now defaults to `1536MiB`, but final 1GB-class graph generation still needs a representative deployment smoke test before it is claimed.
7. Deployment/GitHub safety config and `origin` remote are present. The FastAPI service is publicly reachable through Cloudflare Tunnel at `https://point.passengerpro5.shop/`, with public upload/task/RAG/feedback smoke evidence recorded. Next submission step is committing/pushing only allowed files and deciding whether to keep the local tunnel or migrate to a managed always-on host.
8. Public synthetic demo is now richer and safe: 3 synthetic books, 8 graph nodes, 10 edges, 8 merge/keep/remove decisions, graph compression ratio 0.25, content compression ratio 0.2927, and no private textbook text. RAG quality is protected by executable regression fixtures; current private RAG gate passes 4/4.
9. Optional model/Judge plugin layer exists with no-key `not_configured` fallback for judge/embedding/reranker; live model keys are still needed before claiming model-backed judgment.
10. Use `docs/engineering/second-half/README.md` as the engineering execution index; it links the four worker-authored guides for submission/deploy, public demo payload, RAG retrieval quality, and docs/report/final QA.
11. Midterm-rubric must-fixes are now implemented and Docker-verified: `report/整合报告.md` is a current two-book case report, `docker-compose.yml` and README one-command Docker startup exist, Docker Desktop 4.72.0 can build/run the Compose service locally, `tests/test_rag.py` passes under pytest, public demo content compression is below 30%, and the UI exposes first-class `整合 / RAG / 对话 / 报告` entries with browser evidence.

## Open Questions

- Which GitHub owner/repository should receive the public code push?
- Whether the current Cloudflare Tunnel deployment is enough for demo/submission, or whether to migrate the FastAPI service to Render, Railway, Fly, or another always-on host.
- Which representative large textbook file/package should be used for the final >826MB upload plus graph-generation smoke test.
- Which LLM/API key will be used for extraction, alignment, and report generation beyond the current local rules/RAG fallback?
