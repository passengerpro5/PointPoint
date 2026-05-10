import json

from scripts.build_pointpoint_demo import build_payload


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")


def test_uploaded_prompt_examples_do_not_become_medical_graph_nodes(tmp_path):
    book_title = "第一届AI全栈黑客松赛题"
    chunks_path = tmp_path / "chunks.jsonl"
    manifest_path = tmp_path / "manifest.json"
    images_path = tmp_path / "images.jsonl"

    rows = [
        {
            "id": "prompt-1",
            "book": book_title,
            "page": 1,
            "chunk_index": 0,
            "char_count": 260,
            "text": (
                "开发一个 AI 智能体，对多本教材进行知识整合，构建可视化知识图谱，"
                "支持跨教材去重提纯、RAG 精准问答和 Agent 架构设计。"
                "整合决策示例可能提到炎症、病理学、免疫反应，但这些只是赛题说明中的例子。"
            ),
        },
        {
            "id": "prompt-2",
            "book": book_title,
            "page": 3,
            "chunk_index": 1,
            "char_count": 240,
            "text": (
                "知识图谱需要支持节点点击、缩放拖拽和搜索高亮，可视化需要区分教材来源和出现频次。"
                "RAG 问答必须只基于上下文回答，并给出教材、章节和页码引用。"
            ),
        },
        {
            "id": "prompt-3",
            "book": book_title,
            "page": 8,
            "chunk_index": 2,
            "char_count": 230,
            "text": (
                "Agent 架构说明需要包含模块职责、数据流、Prompt 设计、Embedding 检索、Rerank 重排序和工具调用。"
                "报告需要解释知识图谱、RAG 和压缩比如何满足验收标准。"
            ),
        },
        {
            "id": "prompt-4",
            "book": book_title,
            "page": 9,
            "chunk_index": 3,
            "char_count": 210,
            "text": (
                "教师反馈示例可以追问为什么合并生理学里的炎症和病理学里的炎症反应，"
                "但真实上传的赛题文档主题是多格式解析、知识图谱、RAG、Agent 和整合报告。"
            ),
        },
    ]
    write_jsonl(chunks_path, rows)
    images_path.write_text("", encoding="utf-8")
    manifest_path.write_text(
        json.dumps(
            {
                "books": [
                    {
                        "book": book_title,
                        "file": "prompt.pdf",
                        "pages": 20,
                        "processed_pages": 20,
                        "chunks": len(rows),
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    payload = build_payload(chunks_path, manifest_path, images_path, [])

    labels = {node["label"] for node in payload["graph"]["nodes"] if node.get("status") != "removed"}
    assert payload["inputScope"]["curatedMedicalConcepts"] is False
    assert not labels & {"炎症", "免疫反应", "感染", "肺炎", "休克", "水肿"}
    assert labels & {"Agent", "RAG", "知识图谱", "可视化"}
