# PointPoint 下一版技术方案调研

Date: 2026-05-10

Scope: 针对当前 P0 实现中仍偏规则化的 `embedding/reranker/LLM 判断、章节级摘要生成、教师可调压缩目标、更可靠的 merge/keep/remove 解释`，调研可落地方案，并映射到现有 FastAPI + JSON artifact 架构。

## 结论先行

PointPoint 下一版不要改成重型 GraphRAG/RAGFlow 全家桶。最稳的升级路线是：

```text
现有 page-aware chunks / atomic layer
-> 轻量混合召回 BM25 + dense embedding + alias
-> cross-encoder rerank
-> 结构化 LLM 对齐判定
-> RAPTOR/GraphRAG 式章节摘要树
-> 教师可调 compression policy
-> 可解释、可撤销的 merge / keep / remove 决策账本
```

工程原则：

- 保留当前 artifact-first 架构，不让运行时状态散落在模型调用里。
- 先把质量增强做成可选离线构建脚本，再接入 FastAPI task。
- 短期仍可用本地 JSON/SQLite/numpy；只有教材规模扩大后再接 Qdrant、Milvus 或完整 GraphRAG。
- 所有 LLM 输出必须结构化、可校验、可回源，不接受纯自然语言决策。

## 当前缺口

当前 `scripts/build_pointpoint_demo.py` 已能生成：

- 原子知识点和图片 metadata 层。
- 核心概念节点。
- `merge / keep / remove` 决策。
- 压缩比统计。
- citation RAG 的短摘录。

但质量缺口明显：

1. 检索仍偏关键词和短摘录，不能可靠处理同义词、英文别名、跨章节问法。
2. 重排缺失，top chunks 可能被目录、术语堆叠页或噪声页占据。
3. 跨教材对齐主要靠预设词表和高频词，不足以解释“为什么合并/为什么不合并”。
4. 章节级摘要不是递归生成的，不能稳定支撑“整合压缩到 30%”的教学口径。
5. 教师还不能调节压缩目标，例如按章节保留更多、按考试大纲压得更狠。

## 外部技术模式

### 1. GraphRAG：借索引思想，不照搬完整框架

Microsoft GraphRAG 的索引管线强调从非结构化文本中抽取实体、关系和 claims，并生成多粒度 community summaries / reports，同时写入向量空间。PointPoint 可以借这个思路，把“整本教材综合理解”从单 chunk RAG 升级为章节/主题 summary tree。

PointPoint 落法：

- `entity` 对应教材概念、结构、疾病、机制步骤。
- `relationship` 对应前置、因果、位置、包含、同义/对照。
- `claim` 对应可验证教学命题。
- `community report` 对应章节级、主题级、跨书整合摘要。

不建议现在直接引入完整 GraphRAG，因为当前教材规模小、赛程短、现有 artifact 更容易控制。

Source: https://microsoft.github.io/graphrag/index/overview/

### 2. RAPTOR：适合章节级摘要树

RAPTOR 的核心是递归地 embedding、聚类、摘要 chunks，形成不同抽象层级的 tree；查询时可以在不同摘要层级取证据。这个模式非常适合 PointPoint 的“原文体量 -> <=30% 精华版本”问题。

PointPoint 落法：

```text
L0 chunk: 500-900 字 page-aware chunk
L1 section summary: 同一页/节/局部主题的短摘要，带 citations
L2 chapter summary: 一章内的核心概念、机制链、图像证据
L3 integrated topic summary: 跨教材同主题整合摘要
L4 report summary: 面向教师的 30% 精华报告
```

每一层都保存：

- `source_chunk_ids`
- `source_pages`
- `summary_char_count`
- `compression_ratio`
- `dropped_items`
- `protected_items`

Source: https://arxiv.org/abs/2401.18059

### 3. Hybrid Retrieval：BM25 + dense + RRF 是比纯向量更稳的教材检索

教材问答和概念对齐都不应该只靠向量。医学/教材场景有大量中文名、英文名、缩写和精确术语，BM25 对精确词很强；dense embedding 对同义改写更强。Qdrant 的 hybrid query 文档展示了 sparse vector 和 dense vector 预取，再用 RRF 融合的模式。

PointPoint P1 落法：

```text
candidate_chunks =
  RRF(
    BM25(query, top_k=80),
    dense_embedding(query, top_k=80),
    alias_exact_match(query, top_k=30)
  )
reranked = cross_encoder(query, candidate_chunks[:100])
return diversified_top5_by_book_and_page(reranked)
```

当前 2-7 本教材规模下，第一版可以不用 Qdrant：

- SQLite FTS5 存 BM25。
- `numpy` 或 `sqlite-vec` 存 dense vectors。
- 自写 RRF 函数。
- 后续规模扩大再迁移 Qdrant。

Sources:

- https://qdrant.tech/documentation/search/hybrid-queries/
- https://huggingface.co/BAAI/bge-m3

### 4. BGE-M3 + BGE reranker：中文/多语教材的现实选择

BGE-M3 的模型卡强调 dense retrieval、multi-vector retrieval、sparse retrieval 三种检索能力，同时支持多语言和不同粒度文本。BGE reranker v2-m3 是多语言 reranker，模型卡明确说明 reranker 输入 query 和 passage，直接输出相关性分数。

PointPoint 可选模型组合：

| 层 | 首选 | 轻量替代 | 说明 |
|---|---|---|---|
| embedding | `BAAI/bge-m3` | `bge-small-zh-v1.5` 或 API embedding | 中文/英文混合教材更稳 |
| reranker | `BAAI/bge-reranker-v2-m3` | API rerank 或 MiniLM cross-encoder | 只 rerank top 100，成本可控 |
| LLM 判断 | 支持 JSON schema 的强模型 | 便宜模型 + schema 校验重试 | 只判断候选 pair，不做全量比较 |

Sources:

- https://huggingface.co/BAAI/bge-m3
- https://huggingface.co/BAAI/bge-reranker-v2-m3
- https://www.sbert.net/examples/cross_encoder/applications/README.html

### 5. Structured Outputs：LLM 只输出可校验决策

OpenAI Structured Outputs 文档强调 JSON schema adherence；它比普通 JSON mode 更适合生产结构化字段。PointPoint 的 LLM 不应返回一段“看起来合理”的解释，而应返回一个严格 schema：

```json
{
  "decision": "merge | keep | remove | link",
  "confidence": 0.0,
  "reason": "...",
  "semantic_relation": "same_concept | prerequisite | broader_narrower | adjacent_context | noise",
  "teaching_risk": "low | medium | high",
  "protected_facts": [],
  "source_support": [
    {
      "book": "...",
      "page": 0,
      "chunk_id": "...",
      "claim": "..."
    }
  ],
  "counter_evidence": [],
  "suggested_patch": {}
}
```

落地要求：

- schema 校验失败就重试或降级为 `needs_review`。
- `confidence < 0.75` 的 merge/remove 不能自动接受。
- `teaching_risk=high` 的 remove 必须进入教师复核。
- 所有 `reason` 必须引用至少一条 `source_support`。

Sources:

- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/guides/batch

### 6. RAGAS / claim-level eval：用评估守住可信度

RAGAS 的 RAG 指标包括 context precision、context recall、response relevancy、faithfulness 等。PointPoint 不必完整接入 RAGAS，但应借它的评估口径做 lightweight QA：

- `citation_coverage`: 报告里每条关键 claim 是否至少有一条教材出处。
- `unsupported_claims`: LLM 输出但没有 chunk 支持的 claim 数。
- `retrieval_hit_rate`: gold query 是否命中目标页/目标章节。
- `decision_review_rate`: 低置信度 merge/remove 中有多少进入教师复核。
- `compression_pass`: 内容压缩比是否 <= 教师目标。

Source: https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/

### 7. Docling：作为解析增强，不作为主路径依赖

Docling 支持多文档格式、PDF layout、reading order、table structure、OCR、图片理解和 RAG 框架集成。它适合在 P1 增强解析质量，尤其是教材表格、扫描页和图片说明。

PointPoint 当前不应立即替换 `pypdf` 主路径。建议作为可选 parser：

```text
if docling_available:
  parse with Docling -> structured markdown/json
else:
  pypdf text extraction fallback
```

Source: https://docling-project.github.io/docling/

## 推荐架构

```mermaid
flowchart TD
  A["Textbook chunks + image metadata"] --> B["Index Builder"]
  B --> B1["SQLite FTS5 / BM25"]
  B --> B2["Dense embeddings"]
  B --> B3["Alias table"]
  B1 --> C["Hybrid Retriever"]
  B2 --> C
  B3 --> C
  C --> D["Cross-encoder Reranker"]
  D --> E["Evidence Pack Builder"]
  E --> F["LLM Alignment Judge"]
  F --> G["Decision Ledger"]
  E --> H["Section Summary Tree"]
  H --> I["Compression Planner"]
  G --> I
  I --> J["Integrated KG + Report"]
  J --> K["Teacher Feedback"]
  K --> I
```

## 新增 artifact 设计

### `runtime/index/chunks.sqlite`

保存：

- `chunks(id, book, page, chapter, text, char_count)`
- `aliases(alias, canonical, source)`
- `fts_chunks` 虚拟表

用途：

- BM25 检索。
- alias exact match。
- citation 回源。

### `runtime/index/embeddings.npy` + `runtime/index/embedding_meta.jsonl`

保存：

- chunk / summary / node 的 embedding 向量。
- 对应 id、type、book、page、char_count。

当前教材规模可以用 numpy 余弦相似度；向量库放 P1.5。

### `runtime/artifacts/{project_id}/alignment_candidates.jsonl`

字段：

```json
{
  "candidate_id": "cand-...",
  "left_node_id": "...",
  "right_node_id": "...",
  "signals": {
    "alias_overlap": 0.0,
    "bm25_overlap": 0.0,
    "embedding_similarity": 0.0,
    "rerank_score": 0.0,
    "book_coverage": 0
  },
  "evidence_chunk_ids": []
}
```

### `runtime/artifacts/{project_id}/integration_decisions.jsonl`

字段：

```json
{
  "decision_id": "decision-...",
  "action": "merge",
  "confidence": 0.86,
  "semantic_relation": "same_concept",
  "reason": "...",
  "affected_node_ids": [],
  "result_node_id": "...",
  "source_support": [],
  "counter_evidence": [],
  "teaching_risk": "medium",
  "teacher_status": "pending",
  "compression_effect": {
    "before_nodes": 2,
    "after_nodes": 1,
    "summary_chars_delta": -320
  }
}
```

### `runtime/artifacts/{project_id}/section_summaries.jsonl`

字段：

```json
{
  "summary_id": "sum-...",
  "level": "section | chapter | topic | integrated",
  "book": "...",
  "chapter": "...",
  "topic": "...",
  "summary": "...",
  "source_chunk_ids": [],
  "source_pages": [],
  "protected_facts": [],
  "dropped_items": [],
  "char_count": 0,
  "source_char_count": 0,
  "compression_ratio": 0.0
}
```

### `runtime/artifacts/{project_id}/compression_policy.json`

字段：

```json
{
  "target_ratio": 0.3,
  "min_confidence_for_auto_merge": 0.78,
  "min_confidence_for_auto_remove": 0.86,
  "protect_prerequisites": true,
  "protect_images": true,
  "chapter_weights": {},
  "teacher_locked_nodes": [],
  "teacher_hidden_nodes": []
}
```

## 核心算法

### A. 混合召回

1. 用户问题、节点标签或候选概念进入 query normalizer。
2. 生成 query variants：中文、英文别名、缩写、上位词。
3. BM25 返回 top 80。
4. dense embedding 返回 top 80。
5. alias exact 返回 top 30。
6. RRF 融合，按书籍/章节做 diversity。
7. cross-encoder rerank top 100。
8. 取 top 5-12 构造 evidence pack。

### B. 跨书对齐

不要全量两两比较。候选生成只走三条：

- 同 canonical alias。
- embedding 相似度超过阈值。
- 共同连接到相似的上层主题或章节摘要。

候选 pair 进入 LLM judge。LLM judge 只能输出 schema。决策规则：

| 判定 | 自动接受条件 | 否则 |
|---|---|---|
| merge | confidence >= 0.78 且 teaching_risk != high | pending review |
| keep | 可自动接受 | 保留关系解释 |
| remove | confidence >= 0.86 且 noise/duplicate 证据强 | pending review |
| link | 自动接受，作为非压缩关系 | 可编辑 |

### C. 章节级摘要生成

按 RAPTOR 式树做：

1. 每章 chunk 聚类或按页码窗口聚合。
2. LLM 生成 L1 section summaries，必须列出 protected facts。
3. L1 再聚合成 L2 chapter summary。
4. 不同教材同主题 L2 summary 再生成 L3 integrated topic summary。
5. Report Writer 从 L3/L4 中选入精华报告。

摘要 prompt 必须要求：

- 不生成教材没有的概念。
- 每个核心句子带 source chunk ids。
- 输出 `protected_facts`，防止压缩时误删前置知识。
- 输出 `dropped_items`，给教师审查。

### D. 教师可调压缩

压缩不应只是 `target_ratio=0.3` 常量。教师应能调：

- 总体目标：10% / 20% / 30% / 50%。
- 按章节权重：某章重点多保留。
- 保护策略：保留前置知识、图片节点、教师锁定节点。
- 输出类型：课堂讲义 / 复习提纲 / 图谱节点 / 考前精简。

压缩器按预算工作：

```text
node_score =
  source_coverage
  + graph_centrality
  + teacher_weight
  + prerequisite_bonus
  + citation_quality
  - redundancy_penalty
  - noise_penalty
```

当超过预算：

1. 先缩短摘要。
2. 再合并重复节点。
3. 再隐藏低价值节点。
4. 不自动删除 protected facts。

### E. 决策解释

每条解释固定四段：

1. **判定**：merge / keep / remove / link。
2. **证据**：哪几本书、哪几页、哪些 chunk 支持。
3. **教学影响**：合并后保留了什么，删除/隐藏了什么。
4. **可撤销动作**：教师可以 restore、split、edit reason、lock node。

前端展示时不要只显示一段 reason，而是显示结构化 evidence card。

## 实施路线

### P0+ 一天内可做

1. 新增 `scripts/build_retrieval_index.py`：
   - 读取 `data/textbook_chunks.jsonl`。
   - 写 SQLite FTS5。
   - 生成 alias 表。
   - 不接 embedding 也能跑。

2. 新增 `server/retrieval.py`：
   - 实现 BM25 + alias + RRF。
   - 替换当前 `rag_query` 的简单 token overlap。

3. 新增 `runtime/artifacts/default/compression_policy.json`：
   - 支持前端调 `target_ratio`。
   - 先只影响报告展示和未来任务参数。

4. 改 `integration.decisions` 字段：
   - 保留现有 `type`，补 `action` 兼容字段。
   - 增加 `semantic_relation`、`teaching_risk`、`source_support`。

5. 报告增加“压缩目标由谁设置、哪些节点被保护、哪些内容被隐藏但可恢复”。

### P1 两到三天

1. 接 embedding：
   - 首选 BGE-M3 或 API embedding。
   - 对 chunk、summary、graph node 三类对象都生成 embedding。

2. 接 reranker：
   - `BAAI/bge-reranker-v2-m3` rerank top 100。
   - 没 GPU 时限制 batch size，并允许关闭。

3. 接 LLM structured alignment：
   - 对候选 pair 输出 schema。
   - 失败自动标 `needs_review`。

4. 做 section summary tree：
   - 输出 `section_summaries.jsonl`。
   - 报告从 summary tree 重算。

5. UI 增加：
   - compression slider。
   - decision evidence card。
   - low-confidence review queue。

### P2 可选

- 引入 Docling 作为可选解析器。
- Qdrant hybrid query 替代本地 numpy。
- RAGAS 风格自动评估面板。
- graph community summaries。
- 教师批注版本 diff。

## 需要避免的坑

1. 不要全量所有节点两两 LLM 判断，成本和延迟会爆。
2. 不要把 `remove` 做成真正删除，必须保留可恢复 evidence。
3. 不要只用内容字数压缩比，图谱节点数和教学完整性也要展示。
4. 不要让 LLM 自由写报告数字，报告数字必须来自 artifact。
5. 不要把完整教材 chunk、PDF 或原图推到公开仓库。
6. 不要在没有离线 fallback 的情况下把所有关键能力压在外部 CDN/API 上。

## 最小验收指标

下一版技术增强完成后，应能给出这些数字：

| 指标 | 目标 |
|---|---|
| BM25 top5 命中率 | 手工 gold query >= 70% |
| hybrid+rerank top5 命中率 | 手工 gold query >= 85% |
| LLM 决策 schema parse rate | >= 95% |
| 自动 merge 教师接受率 | >= 80% |
| remove 可恢复率 | 100% |
| citation coverage | 核心报告 claim >= 90% |
| compression pass | 目标 30% 下通过 |
| low-confidence review routing | 100% 进入待复核 |

## 推荐立即执行项

按当前项目状态，最值得先做三件：

1. **把 RAG 从 token overlap 升级为 SQLite FTS5 + alias + RRF**，这是收益最高、风险最低的质量提升。
2. **把决策 schema 补全**，让 merge/keep/remove 从一段 reason 变成 evidence-backed decision card。
3. **新增 section summary tree artifact**，为“30% 精华版”提供真正的章节级压缩底座。

这三项完成后，再接 embedding/reranker/LLM judge。否则模型能力加上去，也会因为 artifact 不完整而难以解释和验收。
