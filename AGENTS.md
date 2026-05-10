# Project Instructions

## Memory Protocol

Before substantial work:
- Read `PLANS.md` and `docs/ops/state.yaml` if present.
- Search `docs/ops/decision-log.md`, `docs/ops/risk-register.md`, `docs/ops/evidence-index.md`, and `docs/ops/agent-memory/` for task-relevant context.
- State relevant constraints, decisions, risks, and next steps before editing.

After substantial work:
- Append a concise handoff entry to `docs/ops/handoff-ledger.jsonl`.
- Add real verification evidence to `docs/ops/evidence-index.md`.
- Record unresolved risks in `docs/ops/risk-register.md`.
- Keep role memory concise and current.
- Do not add long-term rules to this file unless the rule is stable and user-approved.

Memory hygiene:
- Prefer verified facts over assumptions.
- Mark uncertain claims as hypotheses.
- Promote repeated workflows into repo-local skills, tests, or automation only after review.
- Remove or supersede stale memory during memory review.
