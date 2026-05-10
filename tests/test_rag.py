import json
from pathlib import Path

from server.rag import answer_question
from server.retrieval import retrieve_evidence
from scripts.build_retrieval_index import build_retrieval_index


def synthetic_payload() -> dict:
    return {
        "books": [{"title": "病理学"}, {"title": "局部解剖学"}],
        "inputScope": {"selectedBooks": ["病理学", "局部解剖学"]},
        "chunks": [
            {
                "id": "front-matter",
                "bookTitle": "病理学",
                "chapter": "",
                "page": 3,
                "excerpt": "ISBN 版权所有 出版发行 定价 责任编辑 炎症 目录",
                "keywords": ["炎症"],
            },
            {
                "id": "pathology-body",
                "bookTitle": "病理学",
                "chapter": "炎症",
                "page": 85,
                "excerpt": "炎症是局部组织对损伤因子的防御反应，基本病理变化包括变质、渗出和增生。",
                "keywords": ["炎症", "变质", "渗出", "增生", "局部组织"],
            },
            {
                "id": "anatomy-body",
                "bookTitle": "局部解剖学",
                "chapter": "体表定位",
                "page": 24,
                "excerpt": "局部解剖学通过体表标志、层次和毗邻关系辅助解释病变定位。",
                "keywords": ["体表标志", "毗邻", "定位"],
            },
        ],
        "atomic": {"knowledgePoints": []},
        "graph": {
            "nodes": [
                {
                    "id": "node-inflammation",
                    "label": "炎症",
                    "status": "keep",
                    "bookTitles": ["病理学"],
                    "sourceChunkIds": ["pathology-body"],
                }
            ]
        },
    }


def test_answer_question_returns_compact_citation_format_without_text_leakage():
    result = answer_question(synthetic_payload(), "病理学中炎症的基本病理变化有哪些？", top_k=2, synthesize=False)

    assert result["question"] == "病理学中炎症的基本病理变化有哪些？"
    assert result["pipeline"]["llm_synthesis"] == "skipped_for_lui"
    assert result["citations"]

    citation = result["citations"][0]
    assert citation["chunk_id"] == "pathology-body"
    assert citation["book_title"] == "病理学"
    assert citation["page"] == 85
    assert citation["source_type"] == "chunk"
    assert isinstance(citation["score"], float)
    assert "excerpt" in citation
    assert "text" not in citation
    assert "根据服务端 hybrid RAG 检索" in result["answer"]


def test_retrieve_evidence_filters_front_matter_noise_from_top_results():
    ranked, pipeline = retrieve_evidence(
        synthetic_payload(),
        "病理学中炎症的基本病理变化有哪些？",
        top_k=2,
    )

    assert pipeline["retriever"] == "payload_alias_local_semantic_fallback"
    assert pipeline["book_title_terms_removed"] is True
    assert pipeline["sources"]["local_semantic_vector"] >= 1
    assert pipeline["local_semantic"]["status"] == "succeeded"
    assert pipeline["local_semantic"]["provider"] == "local"
    assert pipeline["chunk_contract"]["schema_version"] == "pointpoint.rag.chunk.v2"
    assert ranked
    assert ranked[0]["chunk_id"] == "pathology-body"
    assert all(item["chunk_id"] != "front-matter" for item in ranked)
    assert "变质" in ranked[0]["excerpt"]


def test_build_index_records_chunk_contract_and_quality_fields(tmp_path):
    chunks = tmp_path / "chunks.jsonl"
    index_path = tmp_path / "retrieval.sqlite"
    alias_path = tmp_path / "aliases.json"
    chunks.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "front",
                        "book": "病理学",
                        "page": 3,
                        "text": "ISBN 版权所有 出版发行 定价 责任编辑 炎症 目录 .... ....",
                    },
                    ensure_ascii=False,
                ),
                json.dumps(
                    {
                        "id": "body",
                        "book": "病理学",
                        "chapter": "炎症",
                        "page": 85,
                        "text": "炎症是局部组织对损伤因子的防御反应，基本病理变化包括变质、渗出和增生。",
                    },
                    ensure_ascii=False,
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    result = build_retrieval_index(chunks, index_path, alias_path, with_embeddings=False)

    assert result["chunks"] == 2
    import sqlite3

    conn = sqlite3.connect(index_path)
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        rows = dict(conn.execute("SELECT id, content_type FROM chunks").fetchall())
        front_noise = conn.execute("SELECT noise_score FROM chunks WHERE id = 'front'").fetchone()[0]
    finally:
        conn.close()

    assert meta["chunk_contract_schema"] == "pointpoint.rag.chunk.v2"
    assert rows["front"] == "front_matter"
    assert rows["body"] == "body"
    assert front_noise >= 0.5


def test_rag_quality_fixture_schema_has_actionable_expectations():
    fixture_path = Path(__file__).parent / "fixtures" / "rag_queries.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))

    assert fixture["version"] == 1
    assert fixture["defaults"]["top_k"] >= 3
    assert fixture["defaults"]["forbidden_front_matter_phrases"]
    assert fixture["cases"]

    case_ids = set()
    for case in fixture["cases"]:
        case_ids.add(case["id"])
        expect = case["expect"]
        assert case["question"].strip()
        assert expect.get("required_books")
        assert expect.get("required_phrases") or expect.get("required_page_hints")
        assert expect.get("max_forbidden_front_matter_hits") == 0

    assert len(case_ids) == len(fixture["cases"])
