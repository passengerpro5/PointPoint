# Orchestrator Memory

Purpose: keep concise continuity notes for this role.

## Current Focus

- Repository-local memory mechanism is installed; official prompt has been released and analyzed in `docs/research/official-prompt-analysis-2026-05-10.md`.
- P0 production-shaped PointPoint API service has been built and locally smoke-tested.
- Second-half execution has been re-planned in `docs/research/second-half-development-plan-2026-05-10.md`: public demo thickening and RAG regression fixtures are now implemented; remaining focus is public deploy smoke and docs/report backfill.
- Detailed execution guides are now under `docs/engineering/second-half/README.md` with four worker-authored guides.

## Useful Context

- Future substantial work should start by reading `AGENTS.md`, `PLANS.md`, `docs/ops/state.yaml`, and task-relevant entries in `docs/ops`.
- Local git repository has been initialized; user wants GitHub/public deployment, but first commit/remote/push still need final review plus human GitHub authentication and a chosen repository.
- For reference lookups, use `python3 scripts/search_hackathon_reference.py <terms>` or inspect `docs/knowledge/hackathon-reference/README.md`.
- Official task routing supersedes pre-prompt forecasts: build a multi-textbook knowledge integration agent, not a generic medical QA app.
- Latest API verification used uvicorn on `http://127.0.0.1:8789/`; do not assume that server is still running.

## Blockers

- None.

## Next Proposed Action

- Next step is committing/pushing only allowed files and deploying the FastAPI service, then recording public URL smoke evidence. After that, backfill docs/report with current public payload, RAG regression, Judge dry-run, retrieval, canonical, and section-summary evidence.

## Evidence Links

- See `docs/ops/evidence-index.md`.
