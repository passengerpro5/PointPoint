# Decision Log

Record durable decisions, not transient preferences.

| Date | Decision | Rationale | Evidence | Reopen If |
|---|---|---|---|---|
| 2026-05-09 | Use repository-local files as the source of truth for this workspace's memory mechanism. | The user asked to establish a complete memory mechanism in this workspace, and the selected `agent-memory-system` skill is designed around repo-local rules, plans, state, decisions, risks, evidence, handoffs, role memory, and procedural skills. | `python3 /Users/zhuyicheng/.codex/skills/agent-memory-system/scripts/scaffold_memory_system.py --workspace "$PWD" --project-name "浙大极速黑客松" --stage Discovery --update-agents --with-skills --apply` created the memory scaffold. | The workspace adopts a different canonical memory backend or the user asks to replace this protocol. |
| 2026-05-10 | Use 指指点点 PointPoint as the product brand and PointPoint as the English UI name. | The user formally selected PointPoint after logo exploration; the product needs one public-facing brand across Web UI, README, docs, report, payload, and builder script. | Added `web/assets/pointpoint-logo.svg`; updated header lockup, favicon, `web/data/pointpoint_demo.json`, `scripts/build_pointpoint_demo.py`, README/docs/report/current ops memory; browser screenshots captured under `docs/ops/evidence/pointpoint-workspace-*-2026-05-10.png`. | User selects a new brand or asks to preserve the previous technical codename. |
