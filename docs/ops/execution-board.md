# Execution Board

## Now

- P0 PointPoint two-book case and production-shaped API service are implemented and locally verified.
- Product scope is generic textbook input -> automatic knowledge graph generation; the first private test case is limited to `局部解剖学` and `病理学`.
- Current phase is submission stabilization, guided by `docs/research/second-half-development-plan-2026-05-10.md`.
- Detailed engineering guides are under `docs/engineering/second-half/README.md`.
- Public-safe demo payload has been enriched to 3 synthetic books, 8 nodes, 10 edges, 8 decisions, and 0.25 compression ratio.
- RAG retrieval quality is now covered by executable fixtures and currently passes 4/4 private two-book cases.
- Project graph generation now emits private retrieval index and section-summary tree artifacts.

## Next

- Commit/push only allowed files and deploy the FastAPI service publicly.
- Record public smoke evidence for `/api/health`, `/docs`, homepage, public demo graph, upload/task/RAG/feedback.
- Backfill `report/整合报告.md` and `docs/Agent 架构说明.md` with current artifact statistics, benchmark/smoke evidence, innovation points, and known limits.
- Add public-deploy evidence after push/deploy; local API/task/RAG/Judge/summary-tree evidence is already available.
- Execute the four guide documents in order: submission/deploy, public demo payload, RAG retrieval quality, docs/report/final QA.

## Blocked

- Public GitHub repository and public deployment link are not created in this workspace yet.
- Current graph renderer depends on `unpkg.com` for AntV G6.
- Docker image build has not been verified locally because Docker CLI is unavailable.

## Recent Handoffs

- See `docs/ops/handoff-ledger.jsonl`.
- 2026-05-10: P0 corrected to generic textbook-input product with a `局部解剖学 + 病理学` first case; graph granularity now includes every extracted knowledge-point candidate and every PDF image XObject as metadata-only nodes.
- 2026-05-10: P0 local vertical slice implemented with data builder, static Web app, docs, report, and browser verification screenshots.
- 2026-05-09: Repository-local memory mechanism installed and seeded.
