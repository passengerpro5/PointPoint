# Builder Memory

Purpose: keep concise continuity notes for this role.

## Current Focus

- P0 PointPoint two-book case and production-shaped API service are implemented.
- Product must remain generic textbook input -> automatic knowledge graph generation; current local case is only `局部解剖学` and `病理学`.

## Useful Context

- Data builder: `scripts/build_pointpoint_demo.py`.
- Image metadata extractor: `scripts/extract_textbook_images.py`.
- Compact front-end payload: `web/data/pointpoint_demo.json`.
- Current generation command: `python3 scripts/build_pointpoint_demo.py --include-books '局部解剖学,病理学'`.
- Current payload stats: 2 books, 17,234 atomic knowledge-point candidates, 6,364 metadata-only image figure nodes, 13,354 atomic edges, 31 integration decisions, 0.12% graph compression ratio.
- Frontend graph stage now uses AntV G6 v5 from CDN (`@antv/g6@5.1.1`) as the only graph renderer; old hand-written SVG graph rendering has been removed from the product path.
- Current generated payload is read by the static Web app and converted into G6 nodes/edges with force layout, minimap, tooltip, drag/zoom, re-layout, node highlighting, and teacher-feedback state sync.
- Current Web shell is a KnodeGraph-inspired PointPoint workbench using AntV G6, Lucide icons, and Floating UI popovers from CDN. UI density was mechanically reduced to roughly the user's preferred 80% browser-zoom feel by scaling `web/styles.css` dimensions above 3px by 0.82.
- The right documents/review/node-detail surface is a push drawer, not an absolute overlay. The workspace grid should auto-layout as left directory + canvas + right drawer when open, and left directory + canvas + `0px` drawer column when closed; opening/closing the drawer should resize the canvas and quick extract.
- Static `web/` demos now skip same-origin API probing by default to avoid 404 console noise; API mode is enabled by `?api=1`, `window.POINTPOINT_API_ENABLED=true`, or serving from ports `8789`/`8000`.
- FastAPI service in `server/` serves both `/api/*` and `web/`. It stores projects/uploads/tasks/feedback in SQLite under `POINTPOINT_RUNTIME_DIR`, writes graph artifacts under `runtime/artifacts/{project_id}/`, supports uploaded PDF/TXT/Markdown/DOCX -> graph task generation, and can expose supported PDF image assets from private runtime through `/api/projects/{project_id}/images/{image_id}/asset`.
- Codex local image analysis is wired through `server/vision.py` and `POST /api/projects/{project_id}/images/{image_id}/analyze`. Configure `POINTPOINT_CODEX_LOCAL_BASE_URL`, optional `POINTPOINT_CODEX_LOCAL_API_KEY`, `POINTPOINT_VLM_MODEL=gpt-5.5`, and `POINTPOINT_VLM_REASONING_EFFORT=high`.
- Full PDF-derived text remains local in ignored `data/textbook_chunks.jsonl`; image inventories are also ignored via `data/textbook_images*.jsonl`, `data/textbook_images_manifest*.json`, and `data/textbook_image_assets/`. Do not publish PDFs, full chunks, raw image assets, or image inventories.

## Blockers

- Public deploy is not created yet; GitHub/deployment credentials are not available in-session.
- G6, Lucide, and Floating UI are currently loaded from `unpkg.com`; offline or blocked CDN conditions can break/degrade the graph, icons, or popovers unless vendored or given fallbacks.

## Next Proposed Action

- If continuing P0, handle human-authenticated GitHub push and FastAPI Docker deployment first, then improve auth hardening and concept extraction/alignment quality.

## Evidence Links

- See `docs/ops/evidence-index.md`.
