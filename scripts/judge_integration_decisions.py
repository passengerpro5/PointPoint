#!/usr/bin/env python3
"""Dry-run PointPoint integration decisions through the judge contract."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server.model_clients import (
    DETERMINISTIC_FALLBACK_MODEL,
    OpenAICompatibleClient,
    deterministic_decision_record,
    judge_decision_with_model,
)


DEFAULT_PAYLOAD = Path("web/data/pointpoint_public_demo.json")


def load_payload(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"payload not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"payload is not valid JSON: {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise SystemExit(f"payload must be a JSON object: {path}")
    return payload


def integration_decisions(payload: dict[str, Any]) -> list[dict[str, Any]]:
    integration = payload.get("integration")
    if isinstance(integration, dict) and isinstance(integration.get("decisions"), list):
        return [item for item in integration["decisions"] if isinstance(item, dict)]
    if isinstance(payload.get("decisions"), list):
        return [item for item in payload["decisions"] if isinstance(item, dict)]
    return []


def build_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts: dict[str, int] = {}
    verdict_counts: dict[str, int] = {}
    review_count = 0
    fallback_count = 0
    for record in records:
        status = str(record.get("status") or "unknown")
        verdict = str(record.get("verdict") or "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
        verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1
        review_count += 1 if record.get("required_teacher_review") else 0
        fallback_count += 1 if record.get("deterministic_fallback") else 0
    return {
        "records": len(records),
        "status_counts": status_counts,
        "verdict_counts": verdict_counts,
        "required_teacher_review": review_count,
        "deterministic_fallback": fallback_count,
    }


def judge_records(
    decisions: list[dict[str, Any]],
    *,
    use_model: bool,
    limit: int | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    client = OpenAICompatibleClient.from_env()
    model_status = client.capability_status("judge")
    selected = decisions[:limit] if limit is not None else decisions
    records: list[dict[str, Any]] = []
    for decision in selected:
        if use_model:
            records.append(judge_decision_with_model(decision, client))
            continue
        status = model_status["status"]
        if status == "configured":
            status = "dry_run"
        records.append(
            deterministic_decision_record(
                decision,
                status=status,
                model=DETERMINISTIC_FALLBACK_MODEL,
                model_status=model_status,
            )
        )
    return records, model_status


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Read a PointPoint payload and emit decision-level judge records. "
            "By default this is a no-call dry run and uses deterministic fallback."
        )
    )
    parser.add_argument(
        "payload",
        nargs="?",
        default=str(DEFAULT_PAYLOAD),
        help=f"PointPoint payload JSON path. Default: {DEFAULT_PAYLOAD}",
    )
    parser.add_argument("--limit", type=int, default=None, help="Only judge the first N decisions.")
    parser.add_argument("--use-model", action="store_true", help="Call configured OpenAI-compatible judge model.")
    parser.add_argument("--compact", action="store_true", help="Emit compact JSON instead of indented JSON.")
    parser.add_argument("--out", type=Path, help="Optional output JSON path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload_path = Path(args.payload)
    payload = load_payload(payload_path)
    decisions = integration_decisions(payload)
    records, model_status = judge_records(decisions, use_model=args.use_model, limit=args.limit)
    output = {
        "schema_version": "pointpoint.judge.records.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "payload": str(payload_path),
        "payload_product": payload.get("product", {}).get("name") if isinstance(payload.get("product"), dict) else None,
        "decision_count": len(decisions),
        "emitted_count": len(records),
        "dry_run": not args.use_model,
        "model_status": model_status,
        "summary": build_summary(records),
        "records": records,
    }
    indent = None if args.compact else 2
    text = json.dumps(output, ensure_ascii=False, indent=indent)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    sys.stdout.write(text)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
