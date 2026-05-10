from server.model_clients import deterministic_decision_record
from server.services import infer_feedback_semantics


def test_decision_judge_fallback_contract_includes_evidence_confidence_and_model_status():
    record = deterministic_decision_record(
        {
            "id": "decision-1",
            "action": "merge",
            "resultNodeId": "node-1",
            "confidence": 0.84,
            "source_support": {
                "source_chunk_ids": ["chunk-a"],
                "evidence": [
                    {
                        "chunkId": "chunk-a",
                        "bookTitle": "病理学",
                        "page": 85,
                        "excerpt": "炎症基本病理变化包括变质、渗出和增生。",
                    }
                ],
            },
            "decision_proof": {"thresholds": {"teacher_review": 0.72}},
        },
        model_status={
            "status": "not_configured",
            "provider": "openai_compatible",
            "capability": "judge",
            "model": "deterministic_fallback",
        },
    )

    assert record["contract"] == "pointpoint.decision_judge.v2"
    assert record["confidence"] == 0.84
    assert record["model_status"]["status"] == "not_configured"
    assert record["evidence_ids"] == ["chunk-a"]
    assert record["evidence"][0]["id"] == "chunk-a"
    assert record["verdict"] == "accept"


def test_feedback_semantics_can_override_button_action():
    inferred = infer_feedback_semantics("merge", "不要合并，保留为独立专题", None)

    assert inferred["action"] == "keep"
    assert inferred["semantic_intent"] == "note-overrode-merge"
    assert inferred["semantic_status"].startswith("语义:")

    remove = infer_feedback_semantics("auto", "这个噪声节点可以隐藏", None)
    assert remove["action"] == "remove"
    assert remove["semantic_intent"] == "remove-or-hide"
