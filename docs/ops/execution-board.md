# Execution Board

## Now

- P0 PointPoint two-book case is implemented and locally verified.
- Product scope is generic textbook input -> automatic knowledge graph generation; the first test case is limited to `局部解剖学` and `病理学`.

## Next

- Prepare public submission path: GitHub/public deploy, using only allowed source/demo artifacts.
- Keep PDFs, full extracted chunks, raw image assets, and local image inventories out of public artifacts; deploy only the compact demo payload and metadata-only image figure nodes.
- Decide whether to vendor AntV G6 or add a native fallback before public deployment.

## Blocked

- Public GitHub repository and public deployment link are not created in this workspace yet.
- Current graph renderer depends on `unpkg.com` for AntV G6.

## Recent Handoffs

- See `docs/ops/handoff-ledger.jsonl`.
- 2026-05-10: P0 corrected to generic textbook-input product with a `局部解剖学 + 病理学` first case; graph granularity now includes every extracted knowledge-point candidate and every PDF image XObject as metadata-only nodes.
- 2026-05-10: P0 local vertical slice implemented with data builder, static Web app, docs, report, and browser verification screenshots.
- 2026-05-09: Repository-local memory mechanism installed and seeded.
