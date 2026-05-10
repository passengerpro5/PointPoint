# Project Plan

Project: 浙大极速黑客松
Stage: P0 Production API Service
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

1. Use `docs/research/official-prompt-analysis-2026-05-10.md` as the current official prompt baseline.
2. Build 指指点点 PointPoint, not a generic medical QA assistant.
3. Treat the product as general: any supported textbook set can be placed in `textbooks/` and filtered with `--include-books`; the current test case is not the product boundary.
4. Keep `scripts/extract_textbook_chunks.py`, `scripts/extract_textbook_images.py`, `scripts/search_textbook_chunks.py`, `scripts/search_hackathon_reference.py`, local `data/textbook_chunks.jsonl`, and local `data/textbook_images.jsonl` ready as implementation assets, but keep full-text/image inventories out of public GitHub.
5. Current generated local demo payload uses `--include-books 局部解剖学,病理学`; it contains 2 books, 17,234 atomic knowledge points, 6,364 image metadata nodes, 31 graph decisions, and an AntV G6 front-end.
6. Production API service now exists under `server/`: FastAPI serves `/api/*` plus `web/`, supports projects, uploads, background graph-generation tasks, SQLite persistence, short-excerpt RAG, teacher feedback persistence, public read-only demo, and basic per-user project isolation.
7. Deployment/GitHub safety config is now present: `Dockerfile`, `.dockerignore`, `render.yaml`, `railway.json`, `fly.toml`, and `docs/deployment-runbook.md`. Next submission step is human-authenticated GitHub push plus Render/Railway/Fly deploy and public URL smoke test.

## Open Questions

- Which GitHub owner/repository should receive the public code push?
- Which deployment platform account will be used for the public URL: Render, Railway, or Fly?
- Which LLM/API key will be used for extraction, alignment, and report generation beyond the current local rules/RAG fallback?
