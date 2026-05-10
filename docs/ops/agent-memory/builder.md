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
- The project homepage should keep PointPoint's light cream/orange visual language, not Figma's dark theme. Figma is only a layout reference: current home is `My Projects` plus an orange `New Project` action and a three-column project-card grid.
- Workspace home navigation now lives in the top brand bar: `backToProjects` uses a Home icon beside the PointPoint logo/title, is hidden on the projects home view, and the logo/title lockup itself returns to the projects home.
- Project cards should open the current payload graph directly; `New Project` is the intentional blank-canvas path. The user-provided local path `/UI功能调整` is handled by `web/UI功能调整/index.html`, which redirects to the app root under static hosting.
- Project-card thumbnails should show actual payload graph overview SVGs generated from `graph.nodes`/`graph.edges`, not static title art or fake mini-graph placeholders. Current home renders a `病理学`-scoped overview on the first card and a full-graph overview on the second card.
- The right documents/review/node-detail surface is a push drawer, not an absolute overlay. The workspace grid should auto-layout as left directory + canvas + right drawer when open, and left directory + canvas + `0px` drawer column when closed; opening/closing the drawer should resize the canvas and quick extract.
- File upload should no longer use the old `文件` toolbar button or a right-side upload drawer. Current intended upload surface is a frameless plus icon beside `知识目录` plus global drag/drop anywhere on the page; upload status is shown inside the knowledge directory, and dragged folders are expanded in Chromium through `webkitGetAsEntry`. Do not re-add the removed three-card directory statistic strip unless the user asks for stats elsewhere.
- Upload queue cards in the knowledge directory should show filename, format, size, parse status, an explicit `分析进度` progressbar, and completed/failed visual states. Current progress is derived from upload/task polling phases, not backend-streamed parser percentages.
- Uploaded textbook rows now behave like lightweight layers: each row has a right-side eye/eye-off action and a trash action. Hiding a textbook keeps the row but grays it out and filters that textbook's chapters, concepts, search hits, decisions, and G6 nodes/edges from the current front-end view. Deleting asks for browser confirmation and removes the textbook plus associated visible content from the current front-end state only; no backend artifact deletion endpoint is wired yet.
- `不懂就问` is now a draggable right-bottom LUI-style floating surface. The collapsed capsule defaults to the canvas lower-right; clicking expands a narrower right-side dialogue; dragging the header/capsule stores per-project browser-local position and preserves it across collapse/expand, resize, directory, and right drawer layout changes.
- LUI backend/frontend path is `POST /api/projects/{project_id}/lui/query` -> project RAG citations -> optional Codex-local Responses API synthesis -> graph `focus_node` actions. Defaults are `POINTPOINT_LUI_MODEL=gpt-5.5` and `POINTPOINT_LUI_REASONING_EFFORT=high`. Current machine has no `POINTPOINT_CODEX_LOCAL_BASE_URL`, so evidence shows `lui.status=not_configured`; node dispatch and citation answer still work from deterministic project RAG.
- G6 auto-fit is clamped for very small graphs so 2-node demos do not over-zoom and clip labels; mobile collapsed knowledge-directory content is `display:none` so the rail does not push the canvas below a full viewport.
- Static `web/` demos now skip same-origin API probing by default to avoid 404 console noise; API mode is enabled by `?api=1`, `window.POINTPOINT_API_ENABLED=true`, or serving from ports `8789`/`8000`.
- Workspace search now updates graph highlighting in real time: node label/type/status, source evidence, and linked decisions are scored; matching G6 nodes/edges get orange emphasis while nonmatches dim; the toolbar counter shows match position/count; directory concept rows reorder to matches; ArrowUp/ArrowDown/Enter navigate/open matches.
- FastAPI service in `server/` serves both `/api/*` and `web/`. It stores projects/uploads/tasks/feedback in SQLite under `POINTPOINT_RUNTIME_DIR`, writes graph artifacts under `runtime/artifacts/{project_id}/`, supports uploaded PDF/TXT/Markdown/DOCX -> graph task generation, and can expose supported PDF image assets from private runtime through `/api/projects/{project_id}/images/{image_id}/asset`.
- Database audit layer is implemented in SQLite: `project_artifacts` tracks graph/source/retrieval/summary artifacts, `rag_query_logs` tracks RAG questions and pipeline metadata, and `feedback_messages` stores teacher/system dialogue rows. Public APIs expose these through `/api/projects/{project_id}/artifacts`, `/api/projects/{project_id}/rag/logs`, and `/api/projects/{project_id}/feedback/messages`.
- Retrieval P0+ is now implemented through `scripts/build_retrieval_index.py` and `server/retrieval.py`: SQLite FTS5/BM25 + alias/RRF + payload fallback, with selected-book filtering, front-matter/TOC noise filtering, phrase specificity boosting, and optional cached dense embeddings. Current private two-book index has 1,485 `text-embedding-v4` vectors at 1,024 dims in `chunk_embeddings`; RAG fuses `dense_embedding` only when matching model config is present.
- Canonical artifact P0+ is defined in `server/canonical.py` and exported by `scripts/export_canonical_content.py`; current validate-only export reports 7 source manifests, 2,557 page elements, 5,639 canonical chunks, and 1 artifact version.
- Merge/keep/remove decisions in `scripts/build_pointpoint_demo.py` now include `action`, `semantic_relation`, `teaching_risk`, `source_support`, `counter_evidence`, and `decision_proof`; payload also includes `compressionPolicy` and `compression_policy` with target ratio `0.3`.
- Public demo payload is generated by `scripts/build_public_demo_payload.py`; current public-safe sample is 3 synthetic books, 8 graph nodes, 10 edges, 8 decisions, compression ratio 0.25, and no private textbook terms.
- RAG regression gate is `scripts/evaluate_rag_quality.py` with fixtures in `tests/fixtures/rag_queries.json`; current private gate passes 4/4 and checks selected books, body-page preference, required phrases/pages, and forbidden front-matter strings.
- Optional model/Judge client layer is `server/model_clients.py` with dry-run CLI `scripts/judge_integration_decisions.py`; no-key status is stable `not_configured`, and public dry-run emits 8 deterministic fallback records with 4 accept / 4 needs_teacher_review.
- Section-summary tree is `server/summary_tree.py` plus `scripts/build_section_summaries.py`; graph generation now emits private `runtime/artifacts/{project_id}/source/section_summary_tree.json` alongside retrieval artifacts.
- Codex local image analysis is wired through `server/vision.py` and `POST /api/projects/{project_id}/images/{image_id}/analyze`. Configure `POINTPOINT_CODEX_LOCAL_BASE_URL`, optional `POINTPOINT_CODEX_LOCAL_API_KEY`, `POINTPOINT_VLM_MODEL=gpt-5.5`, and `POINTPOINT_VLM_REASONING_EFFORT=high`.
- Full PDF-derived text remains local in ignored `data/textbook_chunks.jsonl`; image inventories are also ignored via `data/textbook_images*.jsonl`, `data/textbook_images_manifest*.json`, and `data/textbook_image_assets/`. Do not publish PDFs, full chunks, raw image assets, or image inventories.

## Blockers

- Public deploy is not created yet; GitHub/deployment credentials are not available in-session.
- G6, Lucide, and Floating UI are currently loaded from `unpkg.com`; offline or blocked CDN conditions can break/degrade the graph, icons, or popovers unless vendored or given fallbacks.

## Next Proposed Action

- If continuing P0, handle human-authenticated commit/push/deploy first, then backfill report/Agent docs. If continuing quality architecture, add reranker/structured LLM judge evidence on top of the now-live optional embedding layer.

## Evidence Links

- See `docs/ops/evidence-index.md`.
