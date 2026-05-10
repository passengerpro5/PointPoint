"""Build a public-safe synthetic PointPoint payload.

The private demo payload is derived from local textbook chunks and must stay
ignored. This script generates a richer synthetic payload for public GitHub and
deployment smoke tests without copying textbook text, PDFs, or images.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "web" / "data" / "pointpoint_public_demo.json"


BOOKS = [
    {
        "id": "book-structure",
        "title": "结构导论合成教材",
        "rawTitle": "Synthetic Structure Primer",
        "pages": 36,
        "chunks": 4,
        "color": "#2563eb",
    },
    {
        "id": "book-mechanism",
        "title": "机制导论合成教材",
        "rawTitle": "Synthetic Mechanism Primer",
        "pages": 42,
        "chunks": 4,
        "color": "#ea580c",
    },
    {
        "id": "book-teaching",
        "title": "教学整合合成教材",
        "rawTitle": "Synthetic Teaching Integration Primer",
        "pages": 28,
        "chunks": 4,
        "color": "#16a34a",
    },
]


CHUNKS = [
    (
        "syn-chunk-structure-1",
        "book-structure",
        "结构导论合成教材",
        4,
        "第一章 结构定位",
        "结构定位把器官、组织、层次和邻接关系组织成可检索的空间线索，便于学习者从局部位置回到整体系统。",
        ["结构定位", "空间线索", "邻接关系"],
    ),
    (
        "syn-chunk-structure-2",
        "book-structure",
        "结构导论合成教材",
        9,
        "第二章 层次关系",
        "层次关系说明概念可以从系统、器官、组织到细胞逐级展开，图谱节点需要保留上下位关系。",
        ["层次关系", "上位关系", "下位关系"],
    ),
    (
        "syn-chunk-structure-3",
        "book-structure",
        "结构导论合成教材",
        18,
        "第三章 图像证据",
        "图像证据在公开演示中只保留元数据，生产环境可在私有运行目录中关联原始图片、OCR 和视觉模型分析。",
        ["图像证据", "metadata", "OCR"],
    ),
    (
        "syn-chunk-structure-4",
        "book-structure",
        "结构导论合成教材",
        27,
        "第四章 知识定位",
        "知识定位要求每个教学节点能追溯到来源教材、页码、章节和代表性短摘录。",
        ["来源追溯", "页码", "短摘录"],
    ),
    (
        "syn-chunk-mechanism-1",
        "book-mechanism",
        "机制导论合成教材",
        6,
        "第一章 过程机制",
        "过程机制描述事件的触发、变化、结果和反馈，适合作为跨教材合并后的教学主线。",
        ["过程机制", "触发", "反馈"],
    ),
    (
        "syn-chunk-mechanism-2",
        "book-mechanism",
        "机制导论合成教材",
        13,
        "第二章 证据链",
        "证据链把每个结论连接到来源片段、支持强度、反例缺口和教师复核状态。",
        ["证据链", "支持强度", "反例"],
    ),
    (
        "syn-chunk-mechanism-3",
        "book-mechanism",
        "机制导论合成教材",
        24,
        "第三章 相似概念",
        "相似概念不应直接覆盖；系统需要判断同义、上位、补充、冲突和仅仅相关等语义关系。",
        ["相似概念", "语义关系", "冲突"],
    ),
    (
        "syn-chunk-mechanism-4",
        "book-mechanism",
        "机制导论合成教材",
        35,
        "第四章 风险标注",
        "低置信度合并和可能影响教学顺序的删减必须进入教师待审列表，而不是自动发布。",
        ["风险标注", "低置信度", "教师待审"],
    ),
    (
        "syn-chunk-teaching-1",
        "book-teaching",
        "教学整合合成教材",
        5,
        "第一章 教学目标",
        "教学目标把知识点压缩为可讲授的主线，保留前置知识、核心概念和容易混淆的边界。",
        ["教学目标", "前置知识", "概念边界"],
    ),
    (
        "syn-chunk-teaching-2",
        "book-teaching",
        "教学整合合成教材",
        11,
        "第二章 压缩策略",
        "压缩策略把重复节点合并、把目录类噪声移除、把高风险节点保留给教师复核，目标是不超过原始体量的三成。",
        ["压缩策略", "合并", "三成"],
    ),
    (
        "syn-chunk-teaching-3",
        "book-teaching",
        "教学整合合成教材",
        17,
        "第三章 审核闭环",
        "审核闭环记录教师的 merge、keep 和 remove 反馈，并把反馈写回下一轮图谱生成。",
        ["审核闭环", "merge", "keep", "remove"],
    ),
    (
        "syn-chunk-teaching-4",
        "book-teaching",
        "教学整合合成教材",
        22,
        "第四章 报告生成",
        "报告生成需要说明压缩比例、保留理由、删除理由、证据来源和仍需人工判断的风险。",
        ["报告生成", "压缩比例", "人工判断"],
    ),
]


NODES = [
    ("concept-source-trace", "来源追溯", "merged_concept", "evidence", 0.92, 3, ["book-structure", "book-mechanism"], ["syn-chunk-structure-4", "syn-chunk-mechanism-2"], "每个教学节点都应能追溯到来源教材、页码、章节和短摘录。"),
    ("concept-structure-position", "结构定位", "kept_concept", "concept", 0.84, 2, ["book-structure"], ["syn-chunk-structure-1", "syn-chunk-structure-2"], "结构定位把空间线索和层次关系合并为可导航的知识目录。"),
    ("concept-process-mechanism", "过程机制", "merged_concept", "concept", 0.9, 2, ["book-mechanism", "book-teaching"], ["syn-chunk-mechanism-1", "syn-chunk-teaching-1"], "过程机制适合作为跨教材合并后的教学主线。"),
    ("concept-semantic-relation", "语义关系判断", "kept_concept", "decision", 0.88, 2, ["book-mechanism"], ["syn-chunk-mechanism-3"], "相似概念需要区分同义、上位、补充、冲突和相关。"),
    ("concept-compression-policy", "30% 压缩策略", "merged_concept", "policy", 0.94, 3, ["book-teaching", "book-mechanism"], ["syn-chunk-teaching-2", "syn-chunk-mechanism-4"], "压缩策略以三成目标为约束，同时保护高风险教学节点。"),
    ("concept-teacher-review", "教师复核闭环", "kept_concept", "workflow", 0.89, 2, ["book-teaching"], ["syn-chunk-teaching-3"], "教师反馈会改变 merge、keep、remove 状态并进入下一轮图谱生成。"),
    ("concept-image-metadata", "图片元数据证据", "kept_concept", "multimodal", 0.77, 1, ["book-structure"], ["syn-chunk-structure-3"], "公开演示只展示图片元数据，私有运行目录可以关联原始图片和 OCR/VLM 结果。"),
    ("concept-report", "整合报告", "kept_concept", "artifact", 0.8, 1, ["book-teaching"], ["syn-chunk-teaching-4"], "整合报告解释压缩比例、保留理由、删除理由和人工判断风险。"),
]


EDGES = [
    ("edge-trace-policy", "concept-source-trace", "concept-compression-policy", "constrains", 0.86, "没有来源证据的压缩决策不能自动发布。"),
    ("edge-structure-mechanism", "concept-structure-position", "concept-process-mechanism", "complements", 0.78, "结构定位提供 where，过程机制提供 why/how。"),
    ("edge-mechanism-semantic", "concept-process-mechanism", "concept-semantic-relation", "requires", 0.82, "跨教材合并需要先判断语义关系。"),
    ("edge-policy-review", "concept-compression-policy", "concept-teacher-review", "routes_to", 0.92, "低置信度或高风险压缩进入教师复核。"),
    ("edge-image-trace", "concept-image-metadata", "concept-source-trace", "supports", 0.68, "图片元数据是来源证据的一部分。"),
    ("edge-review-report", "concept-teacher-review", "concept-report", "updates", 0.75, "教师反馈会进入最终报告。"),
    ("edge-policy-report", "concept-compression-policy", "concept-report", "explains", 0.84, "报告需要展示压缩比例和策略。"),
    ("edge-semantic-policy", "concept-semantic-relation", "concept-compression-policy", "informs", 0.87, "语义关系影响 merge/keep/remove。"),
    ("edge-structure-trace", "concept-structure-position", "concept-source-trace", "anchors", 0.7, "空间和层次线索需要页码锚点。"),
    ("edge-mechanism-review", "concept-process-mechanism", "concept-teacher-review", "requires_review", 0.72, "主线改写会影响教学顺序，需要复核。"),
]


DECISIONS = [
    ("decision-merge-source-trace", "合并来源追溯规则", "merge", "concept-source-trace", ["kp-source-1", "kp-source-2", "kp-source-3"], ["book-structure", "book-mechanism"], "同义", 0.91, False, "来源教材、页码、章节和短摘录共同构成一个证据追溯规则。"),
    ("decision-keep-structure", "保留结构定位", "keep", "concept-structure-position", ["kp-structure-1", "kp-structure-2"], ["book-structure"], "前置知识", 0.84, True, "结构定位是理解后续机制主线的前置节点。"),
    ("decision-merge-mechanism", "合并过程机制主线", "merge", "concept-process-mechanism", ["kp-mechanism-1", "kp-teaching-1"], ["book-mechanism", "book-teaching"], "互补", 0.88, False, "过程机制和教学目标互补，可合并为跨书主线。"),
    ("decision-keep-semantic-relation", "保留语义关系判断", "keep", "concept-semantic-relation", ["kp-semantic-1", "kp-semantic-2"], ["book-mechanism"], "分类规则", 0.86, True, "语义关系判断会直接影响自动合并边界，应保留。"),
    ("decision-merge-compression-policy", "合并压缩策略", "merge", "concept-compression-policy", ["kp-policy-1", "kp-policy-2", "kp-risk-1"], ["book-teaching", "book-mechanism"], "约束合并", 0.93, False, "30% 目标、噪声删除和高风险复核属于同一压缩策略。"),
    ("decision-keep-teacher-review", "保留教师复核闭环", "keep", "concept-teacher-review", ["kp-review-1", "kp-review-2"], ["book-teaching"], "工作流", 0.89, False, "教师反馈是产品闭环，不应被并入普通报告节点。"),
    ("decision-remove-frontmatter-noise", "移除目录类噪声", "remove", "removed-frontmatter-noise", ["kp-noise-1", "kp-noise-2"], ["book-teaching"], "低教学价值", 0.81, True, "目录、版权页、出版信息只用于定位，不进入默认教学图谱。"),
    ("decision-keep-image-metadata", "保留图片元数据证据", "keep", "concept-image-metadata", ["fig-syn-1", "fig-syn-2", "fig-syn-3"], ["book-structure"], "多模态证据", 0.76, True, "公开演示只保留 metadata，但生产项目可挂接 OCR/VLM。"),
]


def build_chunks() -> list[dict[str, Any]]:
    return [
        {
            "id": chunk_id,
            "book": book_id,
            "bookTitle": title,
            "page": page,
            "chapter": chapter,
            "excerpt": excerpt,
            "keywords": keywords,
        }
        for chunk_id, book_id, title, page, chapter, excerpt, keywords in CHUNKS
    ]


def book_titles(book_ids: list[str]) -> list[str]:
    by_id = {book["id"]: book["title"] for book in BOOKS}
    return [by_id[book_id] for book_id in book_ids if book_id in by_id]


def node_pages(chunk_ids: list[str]) -> list[dict[str, Any]]:
    chunks = {chunk[0]: chunk for chunk in CHUNKS}
    output = []
    for chunk_id in chunk_ids:
        chunk = chunks.get(chunk_id)
        if not chunk:
            continue
        _, book_id, title, page, *_ = chunk
        output.append({"bookId": book_id, "bookTitle": title, "page": page})
    return output


def build_nodes() -> list[dict[str, Any]]:
    return [
        {
            "id": node_id,
            "label": label,
            "type": node_type,
            "conceptType": concept_type,
            "bookIds": book_ids,
            "bookTitles": book_titles(book_ids),
            "pages": node_pages(chunk_ids),
            "frequency": frequency,
            "importance": importance,
            "excerpt": excerpt,
            "sourceChunkIds": chunk_ids,
            "status": "merged" if node_type == "merged_concept" else "kept",
        }
        for node_id, label, node_type, concept_type, importance, frequency, book_ids, chunk_ids, excerpt in NODES
    ]


def build_edges() -> list[dict[str, Any]]:
    return [
        {
            "id": edge_id,
            "source": source,
            "target": target,
            "type": edge_type,
            "weight": weight,
            "reason": reason,
        }
        for edge_id, source, target, edge_type, weight, reason in EDGES
    ]


def support_for(book_ids: list[str], affected_ids: list[str], relation: str) -> dict[str, Any]:
    return {
        "books": [{"id": book_id, "title": title} for book_id, title in zip(book_ids, book_titles(book_ids), strict=False)],
        "evidence_ids": affected_ids,
        "coverage": round(min(1.0, 0.42 + 0.12 * len(affected_ids) + 0.08 * len(book_ids)), 2),
        "relation": relation,
        "notes": "Public synthetic support record; private projects use textbook chunk ids.",
    }


def build_decisions() -> list[dict[str, Any]]:
    decisions = []
    for decision_id, title, action, result_id, affected_ids, book_ids, relation, confidence, review, reason in DECISIONS:
        counter_evidence = []
        if review:
            counter_evidence.append(
                {
                    "type": "needs_teacher_boundary_check",
                    "description": "合成演示标记为需要教师确认的边界或教学顺序问题。",
                }
            )
        decisions.append(
            {
                "id": decision_id,
                "title": title,
                "type": action,
                "action": action,
                "semantic_relation": relation,
                "resultNodeId": result_id,
                "affectedNodeIds": affected_ids,
                "sourceBookIds": book_ids,
                "reason": reason,
                "confidence": confidence,
                "status": "accepted" if not review else "needs_review",
                "teacherStatus": "pending" if review else "accepted",
                "teaching_risk": {
                    "level": "medium" if review else "low",
                    "requires_teacher_review": review,
                    "reason": "影响教学顺序或边界" if review else "证据覆盖充足",
                },
                "source_support": support_for(book_ids, affected_ids, relation),
                "counter_evidence": counter_evidence,
                "decision_proof": {
                    "method": "synthetic_policy_rule",
                    "target_ratio": 0.3,
                    "threshold": 0.8,
                    "confidence": confidence,
                    "evidence_count": len(affected_ids),
                    "teacher_review_required": review,
                },
                "feedbackHistory": [],
            }
        )
    return decisions


def build_atomic() -> dict[str, Any]:
    points = []
    for chunk_id, _, title, page, chapter, excerpt, keywords in CHUNKS:
        for index, keyword in enumerate(keywords, start=1):
            points.append(
                {
                    "id": f"kp-{chunk_id}-{index}",
                    "label": f"{keyword}：{chapter}",
                    "bookTitle": title,
                    "page": page,
                    "sourceChunkId": chunk_id,
                    "excerpt": excerpt,
                }
            )
    figures = [
        {
            "id": f"fig-syn-{index}",
            "label": f"合成图像元数据 {index}",
            "bookTitle": "结构导论合成教材",
            "page": page,
            "imageIndex": index,
            "width": width,
            "height": height,
            "format": "synthetic_metadata",
            "byteSize": 0,
            "publicPayload": "metadata_only",
            "asset_status": "not_in_public_payload",
        }
        for index, (page, width, height) in enumerate(
            [(18, 1200, 800), (19, 960, 720), (21, 1440, 900), (23, 1280, 960)], start=1
        )
    ]
    edges = []
    concept_cycle = [node[0] for node in NODES]
    for index, point in enumerate(points):
        edges.append(
            {
                "source": point["id"],
                "target": concept_cycle[index % len(concept_cycle)],
                "type": "belongs_to_concept",
            }
        )
    for figure in figures:
        edges.append({"source": figure["id"], "target": "concept-image-metadata", "type": "same_page_evidence"})
    return {
        "stats": {
            "knowledge_points": len(points),
            "image_figures": len(figures),
            "atomic_edges": len(edges),
            "image_payload_policy": "metadata_only",
            "image_inventory_source": "public_synthetic_demo",
        },
        "knowledgePoints": points,
        "imageFigures": figures,
        "edges": edges,
    }


def compression_policy(decisions: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": "pointpoint.compression_policy.v1",
        "target_ratio": 0.3,
        "auto_thresholds": {
            "merge_confidence": 0.82,
            "remove_confidence": 0.8,
            "teacher_review_confidence_below": 0.78,
            "max_default_graph_ratio": 0.3,
        },
        "protect": {
            "prerequisite_knowledge": True,
            "image_evidence": True,
            "source_citations": True,
            "protected_node_ids": ["concept-source-trace", "concept-teacher-review", "concept-image-metadata"],
        },
        "teacher_overrides": {
            "locked_node_ids": [
                decision["resultNodeId"]
                for decision in decisions
                if decision["action"] == "keep" or decision["teaching_risk"]["requires_teacher_review"]
            ],
            "hidden_node_ids": ["removed-frontmatter-noise"],
            "hidden_decision_ids": ["decision-remove-frontmatter-noise"],
            "hidden_nodes_are_recoverable": True,
        },
        "optimizer_contract": {
            "allowed_actions": ["merge", "keep", "remove"],
            "must_preserve_fields": ["type", "action", "resultNodeId", "source_support", "decision_proof"],
            "model_required": False,
            "notes": "Public demo uses synthetic deterministic decisions; private projects can attach embedding/reranker/LLM judge outputs.",
        },
    }


def build_payload() -> dict[str, Any]:
    chunks = build_chunks()
    nodes = build_nodes()
    edges = build_edges()
    decisions = build_decisions()
    atomic = build_atomic()
    policy = compression_policy(decisions)
    original_nodes = 32
    integrated_nodes = len(nodes)
    graph_compression_ratio = round(integrated_nodes / original_nodes, 4)
    content_compression_ratio = round(
        len(chunks) / max(1, atomic["stats"]["knowledge_points"] + atomic["stats"]["image_figures"]), 4
    )
    target_ratio = 0.3
    target_met = graph_compression_ratio <= target_ratio and content_compression_ratio <= target_ratio
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "product": {
            "name": "PointPoint",
            "positioning": "可以输入任意教材并自动生成知识图谱的通用产品。",
            "domainAgnostic": True,
            "currentTestCaseOnly": False,
        },
        "inputScope": {
            "mode": "public_synthetic_demo",
            "includeBooks": [],
            "selectedBooks": [book["title"] for book in BOOKS],
            "sourceDirectory": "runtime/uploads/",
        },
        "testCase": {
            "name": "公开合成演示",
            "purpose": "用于公开 GitHub 和公网部署的默认样例，不包含教材原文、PDF 或图片 bytes。",
            "books": [book["title"] for book in BOOKS],
        },
        "granularity": {
            "defaultGraphLayer": "integrated",
            "atomicGraphLayer": "atomic",
            "knowledgePointRule": "每个可教学句段生成一个 knowledge_point 节点。",
            "imageRule": "每个可枚举 image object 生成一个 image_figure metadata 节点。",
            "publicCopyrightBoundary": "公开样例只包含合成文本和图片 metadata，不包含教材原文、PDF 或图片 bytes。",
        },
        "compression_method": "synthetic public sample; production projects are generated from uploaded runtime files",
        "compressionPolicy": policy,
        "compression_policy": policy,
        "books": BOOKS,
        "chunks": chunks,
        "graph": {
            "nodes": nodes,
            "edges": edges,
            "layers": {
                "integrated": {"nodes": len(nodes), "edges": len(edges)},
                "atomic": {
                    "knowledgePoints": atomic["stats"]["knowledge_points"],
                    "imageFigures": atomic["stats"]["image_figures"],
                    "edges": atomic["stats"]["atomic_edges"],
                },
            },
        },
        "atomic": atomic,
        "integration": {
            "stats": {
                "original_nodes": original_nodes,
                "integrated_nodes": integrated_nodes,
                "removed_nodes": original_nodes - integrated_nodes,
                "graph_compression_ratio": graph_compression_ratio,
                "content_compression_ratio": content_compression_ratio,
                "target_ratio": target_ratio,
                "target_met": target_met,
                "teacher_review_required": sum(
                    1 for decision in decisions if decision["teaching_risk"]["requires_teacher_review"]
                ),
            },
            "decisions": decisions,
        },
        "rag": {
            "suggestedQuestions": [
                "PointPoint 如何把多本教材压缩到 30% 以内？",
                "为什么相似概念不能直接合并？",
                "教师反馈会怎样影响下一轮图谱？",
            ]
        },
        "report": {
            "summary": "公开合成演示展示 PointPoint 的图谱、压缩决策、RAG 和教师反馈链路。",
            "bullets": [
                "默认公开样例不包含受版权保护教材内容。",
                "生产项目通过上传文件和后台任务生成私有 artifact。",
                "压缩策略、证据链和教师复核字段与私有教材项目保持同一合同。",
                "教师反馈通过 API 或本地 fallback 写回决策状态。",
            ],
        },
    }


def validate_payload(payload: dict[str, Any]) -> None:
    decisions = payload.get("integration", {}).get("decisions", [])
    required = {"type", "action", "semantic_relation", "source_support", "counter_evidence", "decision_proof"}
    for decision in decisions:
        missing = required - set(decision)
        if missing:
            raise ValueError(f"{decision.get('id')} missing {sorted(missing)}")
    ratio = payload["integration"]["stats"]["graph_compression_ratio"]
    if ratio > payload["compression_policy"]["target_ratio"]:
        raise ValueError(f"graph compression ratio {ratio} exceeds target")
    content_ratio = payload["integration"]["stats"]["content_compression_ratio"]
    if content_ratio > payload["compression_policy"]["target_ratio"]:
        raise ValueError(f"content compression ratio {content_ratio} exceeds target")
    if not payload["integration"]["stats"]["target_met"]:
        raise ValueError("compression target_met is false")
    if len(payload.get("graph", {}).get("nodes", [])) < 6:
        raise ValueError("public demo graph is too thin")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output public demo JSON path.")
    parser.add_argument("--check", action="store_true", help="Validate output path instead of writing.")
    args = parser.parse_args()

    if args.check:
        payload = json.loads(args.out.read_text(encoding="utf-8"))
        validate_payload(payload)
        print(
            json.dumps(
                {
                    "ok": True,
                    "nodes": len(payload["graph"]["nodes"]),
                    "edges": len(payload["graph"]["edges"]),
                    "decisions": len(payload["integration"]["decisions"]),
                    "target_met": payload["integration"]["stats"]["target_met"],
                },
                ensure_ascii=False,
            )
        )
        return

    payload = build_payload()
    validate_payload(payload)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "wrote": str(args.out),
                "nodes": len(payload["graph"]["nodes"]),
                "edges": len(payload["graph"]["edges"]),
                "decisions": len(payload["integration"]["decisions"]),
                "target_met": payload["integration"]["stats"]["target_met"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
