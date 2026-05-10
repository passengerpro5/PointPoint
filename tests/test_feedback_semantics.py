import json

from server import db, services
from server.config import Settings


def test_persist_feedback_applies_semantics_to_payload_graph(tmp_path, monkeypatch):
    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir(parents=True)
    settings = Settings(runtime_dir=runtime_dir, db_path=runtime_dir / "pointpoint.sqlite3")
    monkeypatch.setattr(db, "settings", settings)
    monkeypatch.setattr(services, "settings", settings)

    project = services.create_project("feedback-test", owner_id="tester")
    payload_path = services.artifact_path(project["id"])
    payload = {
        "graph": {
            "nodes": [
                {"id": "node-merged", "label": "炎症", "status": "merged"},
                {"id": "node-source", "label": "炎症反应", "status": "active"},
            ],
            "edges": [],
        },
        "integration": {
            "decisions": [
                {
                    "id": "decision-1",
                    "action": "merge",
                    "resultNodeId": "node-merged",
                    "affectedNodeIds": ["node-source"],
                    "feedbackHistory": [],
                }
            ]
        },
    }
    services.write_json(payload_path, payload)
    with db.connect() as conn:
        conn.execute("UPDATE projects SET payload_path = ? WHERE id = ?", (str(payload_path), project["id"]))

    result = services.persist_feedback(
        project["id"],
        {
            "decision_id": "decision-1",
            "action": "auto",
            "note": "这个噪声节点可以隐藏",
            "author": "teacher",
        },
        owner_id="tester",
    )
    updated = json.loads(payload_path.read_text(encoding="utf-8"))
    node_by_id = {node["id"]: node for node in updated["graph"]["nodes"]}
    decision = updated["integration"]["decisions"][0]

    assert result["decision"]["action"] == "remove"
    assert decision["semanticStatus"] == "语义:remove-or-hide"
    assert decision["feedbackHistory"][0]["semanticIntent"] == "remove-or-hide"
    assert node_by_id["node-merged"]["status"] == "removed"
    assert node_by_id["node-source"]["status"] == "removed"

    services.persist_feedback(
        project["id"],
        {
            "decision_id": "decision-1",
            "action": "auto",
            "note": "不要删除，保留为独立专题",
            "author": "teacher",
        },
        owner_id="tester",
    )
    restored = json.loads(payload_path.read_text(encoding="utf-8"))
    restored_nodes = {node["id"]: node for node in restored["graph"]["nodes"]}
    assert restored["integration"]["decisions"][0]["action"] == "keep"
    assert restored_nodes["node-merged"]["status"] == "active"
