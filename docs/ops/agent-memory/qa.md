# Qa Memory

Purpose: keep concise continuity notes for this role.

## Current Focus

- P0 two-book PointPoint case and production API smoke verification passed locally.

## Useful Context

- Verification run covered image metadata extraction, two-book data build, Python syntax, JS syntax, HTML parse, JSON schema assertions, old fixed-corpus wording scan, local HTTP 200 checks, Chrome headless desktop/mobile rendering, G6 canvas render, citation RAG, teacher feedback state update, and the PointPoint brand/logo rename.
- Current brand screenshots are stored at `docs/ops/evidence/pointpoint-workspace-desktop-2026-05-10.png` and `docs/ops/evidence/pointpoint-workspace-mobile-2026-05-10.png`.
- Latest brand QA confirmed `PointPoint` in the header, `web/assets/pointpoint-logo.svg` loading as favicon/logo asset, `web/data/pointpoint_demo.json` loading over HTTP, and payload `product.name=PointPoint`.
- Latest UI-density QA confirmed the 100% browser zoom workspace at `2048x1280`: brandbar 72px, toolbar 61px, no horizontal overflow, Lucide icons installed, Floating UI available, and no console/log errors after static API probing was disabled. Interaction screenshots include add-node modal/type menu, manual node inspector, export menu, force menu, and review panel under `docs/ops/evidence/pointpoint-*-2026-05-10.png`.
- Latest knowledge-directory QA confirmed the old left filter panel is now a default-collapsed `知识目录` rail: desktop collapsed width 56px, expanded width 389px, mobile collapsed width 56px, no horizontal overflow, no console errors, and no visible `过滤器` text. Screenshots include `pointpoint-knowledge-directory-collapsed-2026-05-10.png`, `pointpoint-knowledge-directory-2026-05-10.png`, and `pointpoint-knowledge-directory-mobile-collapsed-2026-05-10.png`.
- Latest API QA used uvicorn on `127.0.0.1:8789` with a temporary `POINTPOINT_RUNTIME_DIR`; verified health, public demo, project creation, Markdown upload, async graph generation, graph read, RAG citation, feedback persistence, public-demo write rejection, and cross-user access rejection.
- Latest RAG QA used `server/rag.py` directly plus uvicorn on `127.0.0.1:8790`; verified hybrid keyword + hashed embedding retrieval, rerank metadata, 3 citations, and explicit `llm_synthesis: not_configured` fallback.
- Latest image QA used `scripts/extract_textbook_images.py --include-books 病理学 --limit-pages 2 --asset-dir /tmp/...`; verified 2 image metadata rows and 2 private runtime assets with `asset_status=available_private_runtime`.
- Latest VLM bridge QA verified fallback behavior only: no `POINTPOINT_CODEX_LOCAL_BASE_URL` configured, so `server.vision.analyze_image_with_codex_local` returns `not_configured` with model `gpt-5.5` and reasoning `high`.
- Latest drawer QA supersedes the previous overlay approach: right documents/review/node detail is now a push drawer that participates as a collapsible third grid column. At `1365x900`, review open columns were `55.75px 941.25px 368px`, closed columns `55.75px 1309.25px 0px`, and expanded directory + documents columns were `270.594px 726.406px 368px`; controls/RAG/upload/empty states were contained, quick extract stayed inside canvas, no horizontal overflow, and `merge`/`keep`/`remove` labels were not clipped.
- Latest no-tour QA confirmed the project page and `病理学` workspace load with no tour DOM/text, no horizontal overflow, and no page console/log errors. Evidence screenshot: `docs/ops/evidence/pointpoint-no-tour-workspace-2026-05-10.png`.

## Blockers

- Public deployment URL has not been verified.
- Docker image build could not be run locally because Docker CLI is not installed.
- G6/Lucide/Floating UI CDN dependency remains a public-demo risk.

## Next Proposed Action

- For next QA pass, verify Docker/platform build, public deployment URL, `/api/health`, `/docs`, upload/task/RAG/feedback on the public service, and confirm public artifact does not include `textbooks/*.pdf`, full `data/textbook_chunks*.jsonl`, `data/textbook_images*.jsonl`, raw image assets, or local-only manifests.

## Evidence Links

- See `docs/ops/evidence-index.md`.
