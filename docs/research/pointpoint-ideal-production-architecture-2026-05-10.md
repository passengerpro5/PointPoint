# PointPoint 完美版生产级技术架构

Date: 2026-05-10

Premise: 本方案不以 5 小时比赛、单机算力或短期开发周期为约束，而以稳定完成度、教学质量、可审计、可回滚、可持续迭代为目标。它是 PointPoint 的理想生产架构，不是当前 P0 的轻量实现计划。

## 一句话结论

PointPoint 完美版不是“教材 RAG + 图谱可视化”，而是一个 **教材知识编译系统**：

```text
多格式教材
-> 多解析器一致性校验
-> canonical content model
-> 多模态索引 + 知识图谱 + 摘要树
-> 结构化 LLM / VLM 事实抽取
-> 跨教材实体消歧与 merge/keep/remove 证明
-> 约束优化式 30% 压缩
-> 教师审阅工作流
-> 可版本化知识图谱、精华教材、RAG、报告、评估面板
```

系统的核心目标是：**任何被保留、合并、隐藏、删除或摘要化的知识，都能解释原因、追溯来源、被教师修改、被系统重算、被评估指标验证。**

## 顶层架构

```mermaid
flowchart TD
  A["教材输入层"] --> B["解析与版面理解层"]
  B --> C["Canonical Content Store"]
  C --> D["多模态索引层"]
  C --> E["知识抽取与图谱构建层"]
  C --> F["章节/主题摘要树"]
  D --> G["Evidence Retrieval Service"]
  E --> H["Cross-book Alignment Engine"]
  F --> I["Compression Planner"]
  G --> H
  H --> J["Decision Ledger"]
  J --> I
  I --> K["Integrated Knowledge Graph"]
  K --> L["Teacher Review Workflow"]
  L --> J
  K --> M["Citation RAG / Report / Export"]
  M --> N["Evaluation and Audit System"]
  N --> H
  N --> I
```

## 核心设计原则

1. **源材料永不丢失**：原始 PDF、页图、解析结果、chunk、图谱、摘要、决策都版本化保存。
2. **所有 AI 输出都必须结构化**：概念、关系、摘要、决策、解释、报告都走 schema，不接受不可校验的自由文本。
3. **多模型共识而不是单模型独断**：关键 merge/remove 由 embedding、reranker、LLM judge、规则、图谱上下文和教师反馈共同决定。
4. **删除是视图隐藏，不是证据删除**：`remove` 只影响核心图谱和精华报告，不删除原文证据。
5. **压缩是约束优化问题**：30% 不是简单摘要长度，而是有保护项、预算、覆盖率、教师权重和教学风险约束的优化。
6. **人类审阅是主流程**：教师不是事后纠错，而是工作流中的 approval gate。
7. **全链路可观测**：每次模型调用、检索、重排、图谱变更、压缩决策、报告生成都有 trace、版本和质量指标。

## 1. 教材输入与版本层

### 1.1 输入格式

完美版支持：

- PDF: 文本型、扫描型、双栏、图表密集、公式密集。
- Markdown / TXT。
- DOCX / PPTX / XLSX。
- HTML / EPUB。
- 图片页、截图、教师手写补充材料。

### 1.2 原始资产存储

使用对象存储保存不可变原件：

```text
s3://pointpoint-assets/{tenant}/{project}/{source_id}/original
s3://pointpoint-assets/{tenant}/{project}/{source_id}/pages/page_0001.png
s3://pointpoint-assets/{tenant}/{project}/{source_id}/derived/*
```

每个 source 建 manifest：

```json
{
  "source_id": "src-...",
  "sha256": "...",
  "filename": "...",
  "mime_type": "application/pdf",
  "page_count": 0,
  "copyright_policy": "private_only | public_excerpt_only",
  "created_at": "...",
  "parser_runs": []
}
```

原件以 hash 做去重；任何 public demo 只用合成样例或短摘录，不发布教材全文。

## 2. 解析与版面理解层

完美版不依赖单一 parser。采用 **parser ensemble + confidence fusion**。

### 2.1 Parser pipeline

```mermaid
flowchart LR
  A["PDF/Page"] --> B["Fast text parser"]
  A --> C["Layout parser"]
  A --> D["OCR/parser"]
  A --> E["Visual retriever embedding"]
  B --> F["Parser Fusion"]
  C --> F
  D --> F
  E --> F
  F --> G["Canonical Page Elements"]
```

建议组件：

- `pypdf/pdfminer`: 快速文本抽取。
- Docling: PDF layout、reading order、table structure、OCR、image understanding。
- Unstructured: 多文件类型 partition、semantic elements、hi_res PDF fallback。
- PaddleOCR PP-StructureV3: 中文教材表格、公式、版面、阅读顺序、图表解析增强。
- ColPali / ColQwen: 直接把页面图像做视觉检索，处理 OCR/版面失败和图表密集页。

依据：

- Docling 支持多格式文档转换、PDF layout、reading order、table structure、OCR、图片理解和 RAG 集成。
- Unstructured 的 partition 支持 PDF/DOCX/PPTX/XLSX/CSV/HTML/TXT 等，并有 fast/hi_res/ocr_only PDF 策略。
- PP-StructureV3 强化 layout detection、table recognition、formula recognition、chart understanding 和 reading order。
- ColPali 论文指出文档页面包含视觉结构、表格、字体和图形，直接页面图像 embedding 可补足纯文本检索不足。

Sources:

- https://docling-project.github.io/docling/
- https://docs.unstructured.io/open-source/core-functionality/partitioning
- https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-StructureV3/PP-StructureV3.html
- https://arxiv.org/abs/2407.01449

### 2.2 Canonical page element

每个页面元素统一成：

```json
{
  "element_id": "el-...",
  "source_id": "src-...",
  "page": 12,
  "bbox": [0, 0, 100, 100],
  "type": "title | paragraph | figure | table | formula | caption | footnote | toc | bibliography",
  "text": "...",
  "markdown": "...",
  "html": "...",
  "image_ref": "s3://...",
  "parser_votes": [
    {"parser": "docling", "type": "paragraph", "confidence": 0.91},
    {"parser": "pp_structure", "type": "paragraph", "confidence": 0.87}
  ],
  "quality_flags": ["low_ocr_confidence", "multi_column_uncertain"],
  "provenance": {
    "sha256": "...",
    "parser_run_id": "parse-..."
  }
}
```

### 2.3 Parser fusion

对同页多 parser 输出做融合：

- 文本一致性：字符级/词级 overlap。
- 版面一致性：bbox IoU。
- 阅读顺序一致性：order Kendall tau。
- 表格一致性：cell structure match。
- OCR confidence。
- 人工抽样校验反馈。

输出 `parse_quality_score`。低分页面进入人工/高成本 VLM 修复队列。

## 3. Canonical Content Model

完美版把所有中间产物放入统一内容模型，避免每个模块各自发明字段。

### 3.1 内容层级

```text
source
  chapter
    section
      page
        element
          chunk
            claim
              atomic_knowledge_point
```

### 3.2 关键表

推荐存储：

- Postgres: canonical metadata、任务状态、版本、权限、审阅。
- Object Storage: 原件、页图、parser 输出、导出物。
- OpenSearch/Elasticsearch: BM25 / full-text / faceted search。
- Milvus 或 Qdrant: dense / sparse / visual multi-vector search。
- Neo4j 或 Neptune: 教材知识图谱、跨书关系、版本关系。
- Data lake: JSONL/Parquet immutable artifacts。

不建议把所有东西硬塞一个数据库。完美版应该多存储分工：

| 存储 | 职责 |
|---|---|
| Postgres | 元数据、项目、用户、任务、审阅状态 |
| Object Storage | 原件、页图、导出、不可变 artifact |
| OpenSearch | 中文/英文全文检索、BM25、过滤 |
| Vector DB | dense/sparse/visual embeddings |
| Graph DB | 概念、关系、决策、溯源路径 |
| Warehouse | 评估、训练数据、质量趋势 |

## 4. 索引层

完美版索引不止一种 embedding。

### 4.1 索引对象

需要索引：

- raw chunks。
- page elements。
- figures/tables/captions。
- claims。
- atomic knowledge points。
- concepts。
- section summaries。
- chapter summaries。
- integrated topic summaries。
- decisions。

### 4.2 多向量设计

每个对象可以有多种向量：

```json
{
  "object_id": "kp-...",
  "object_type": "knowledge_point",
  "dense_text_embedding": "...",
  "sparse_embedding": "...",
  "visual_page_embedding": "...",
  "caption_embedding": "...",
  "graph_context_embedding": "...",
  "metadata": {
    "book": "...",
    "chapter": "...",
    "page": 12,
    "concept_type": "mechanism"
  }
}
```

Milvus 的 multi-vector hybrid search 支持多个 vector field，并适合 text+image、dense+sparse 组合；Qdrant hybrid query 也支持 sparse/dense 预取和融合。完美版可二选一，核心是多路召回统一重排。

Sources:

- https://milvus.io/docs/multi-vector-search.md
- https://qdrant.tech/documentation/search/hybrid-queries/

### 4.3 Retrieval route

```mermaid
flowchart TD
  Q["Query / alignment task"] --> N["Query normalizer"]
  N --> A["Alias exact"]
  N --> B["BM25"]
  N --> C["Dense text"]
  N --> D["Sparse vector"]
  N --> E["Visual page"]
  N --> F["Graph traversal"]
  A --> R["RRF / learned fusion"]
  B --> R
  C --> R
  D --> R
  E --> R
  F --> R
  R --> X["Cross-encoder rerank"]
  X --> Y["Diversity + source coverage"]
  Y --> Z["Evidence Pack"]
```

### 4.4 重排层

分两级：

1. Cross-encoder reranker：query-passage relevance。
2. LLM evidence selector：判断证据是否真正支持 claim / decision。

中文/多语教材优先：

- BGE-M3 embedding。
- BGE-reranker-v2-m3。
- 视觉页检索用 ColPali/ColQwen。

## 5. 知识抽取层

知识抽取要从“概念提取”升级到“教学知识编译”。

### 5.1 抽取对象

```text
Entity:
  概念、结构、组织、器官、疾病、病理过程、机制步骤、实验/检查、图像对象、表格项

Relationship:
  part_of, located_in, causes, leads_to, manifests_as, prerequisite_of,
  contrasts_with, same_as, broader_than, narrower_than, supports, appears_on_same_page

Claim:
  可验证教学命题，例如“炎症的基本病变包括变质、渗出和增生”

Teaching Unit:
  可讲授知识单元，例如定义、机制、分类、例子、误区、图文证据
```

### 5.2 抽取策略

每章至少三轮抽取：

1. **结构抽取**：章节、标题、层级、图表、表格。
2. **知识抽取**：entities、relations、claims、teaching units。
3. **审计抽取**：source support、counter evidence、uncertain items、needs teacher review。

LLM 输出严格 schema：

```json
{
  "entities": [],
  "relations": [],
  "claims": [],
  "teaching_units": [],
  "uncertain_items": [],
  "source_spans": []
}
```

### 5.3 多模型交叉验证

关键抽取不依赖单模型：

- 模型 A 做抽取。
- 模型 B 做批判与缺漏检查。
- 模型 C 或规则系统做 schema / citation / ontology 校验。
- 只有通过 quality gate 的实体关系进入主图谱；否则进入 candidate graph。

## 6. 知识图谱层

### 6.1 双图设计

完美版应有两个图：

1. **Evidence Graph**：全量证据图，包含每个 chunk、claim、page、figure、table。
2. **Teaching Graph**：面向教师的整合图，包含核心概念、机制、关系、决策状态。

```text
Evidence Graph: 高召回、不可随意删
Teaching Graph: 高精度、可压缩、可审阅
```

### 6.2 图谱数据库

Neo4j/Neptune 可承载：

- 概念关系。
- 多跳追溯。
- 教材版本差异。
- prerequisite chain。
- merge decision lineage。
- teacher feedback patch graph。

Neo4j 官方文档包含 GraphRAG for Python、vector search indexes、Graph Data Science 等相关能力；完美版可以让 graph database 成为主系统，不只是前端显示 JSON。

Source: https://neo4j.com/docs/

### 6.3 图谱版本

每次生成不覆盖原图，而是生成版本：

```text
graph_version:
  v1 raw extraction
  v2 normalized concepts
  v3 alignment decisions
  v4 teacher approved
  v5 compressed 30%
```

每个版本记录：

- inputs hash。
- parser versions。
- model versions。
- prompt versions。
- decision policy。
- teacher patches。
- evaluation metrics。

## 7. 跨教材对齐与去重

这是系统最关键部分。

### 7.1 Alignment candidate generation

候选来源：

- exact alias。
- bilingual alias。
- embedding similarity。
- graph neighborhood similarity。
- shared source claims。
- same figure/table caption topic。
- prerequisite/causal chain overlap。
- chapter/section semantic mapping。

### 7.2 Entity resolution

用多阶段消歧：

```text
candidate pair
-> lexical/alias score
-> embedding score
-> graph-context score
-> source-claim overlap
-> LLM semantic judge
-> contradiction detector
-> teaching-risk classifier
-> decision proposal
```

### 7.3 决策类型

不要只有三类。完美版至少：

| action | 含义 |
|---|---|
| `merge_same` | 同一概念，合并 |
| `merge_alias` | 别名/中英名，合并并保留 alias |
| `keep_distinct` | 名称相近但语义不同 |
| `keep_granularity` | 上下位或粒度不同，保留并建关系 |
| `link_prerequisite` | 前置知识关系 |
| `link_causal` | 机制/因果关系 |
| `hide_noise` | 噪声隐藏 |
| `hide_duplicate` | 被更完整节点覆盖 |
| `needs_review` | 证据不足或教学风险高 |
| `conflict` | 教材间表述冲突 |

### 7.4 决策证明对象

每条决策必须是一个可展示对象：

```json
{
  "decision_id": "dec-...",
  "action": "keep_granularity",
  "confidence": 0.84,
  "why": {
    "short": "两者相关但不是同义",
    "semantic_relation": "prerequisite",
    "teaching_impact": "保留正常结构 -> 病变定位链路"
  },
  "evidence": {
    "supporting_spans": [],
    "counter_spans": [],
    "graph_paths": [],
    "summary_refs": []
  },
  "compression_effect": {
    "before_nodes": 2,
    "after_nodes": 2,
    "summary_chars_delta": 0
  },
  "risk": {
    "teaching_risk": "medium",
    "reason": "如果合并会丢失前置解剖知识"
  },
  "status": "proposed | accepted | rejected | teacher_modified",
  "lineage": []
}
```

## 8. 章节级摘要树与精华教材生成

### 8.1 摘要树层级

```text
L0: page chunk / element
L1: section evidence summary
L2: chapter teaching summary
L3: cross-book topic summary
L4: integrated discipline map
L5: 30%精华教材
```

每一层都要保存 citations、protected facts 和 dropped items。

### 8.2 摘要生成不是一次 prompt

每层摘要需要四步：

1. **extractive skeleton**：从原文抽取必须保留的句子/claims。
2. **abstractive compression**：LLM 压缩成可读讲义。
3. **claim verification**：逐 claim 回源校验。
4. **coverage audit**：检查重要知识点是否丢失。

### 8.3 Protected facts

压缩时必须保护：

- 定义。
- 分类/分型。
- 关键机制链。
- 前置知识。
- 图表解释。
- 课程目标指定内容。
- 教师锁定节点。
- 高中心性图谱节点。
- 高考试/教学权重节点。

## 9. 30% 压缩：约束优化架构

完美版把压缩看成优化问题。

### 9.1 目标函数

```text
maximize:
  teaching_coverage
  + citation_support
  + graph_connectivity
  + prerequisite_preservation
  + teacher_priority
  + summary_readability
  - redundancy
  - noise
  - unsupported_claim_risk

subject to:
  output_char_count <= target_ratio * source_effective_char_count
  protected_facts must be included
  every included claim has citation
  high-risk decisions require teacher approval
```

### 9.2 可调 policy

```json
{
  "target_ratio": 0.3,
  "mode": "teaching_handout | exam_review | graph_only | concise_report",
  "course_objectives": [],
  "chapter_weights": {},
  "protected_concept_ids": [],
  "hidden_concept_ids": [],
  "must_include_relation_types": ["prerequisite_of", "causes"],
  "min_citation_coverage": 0.95,
  "min_graph_connectivity": 0.85
}
```

### 9.3 压缩输出

输出不止一份 Markdown：

- integrated graph。
- 精华教材 Markdown/PDF。
- 教师审阅版 diff。
- 学生复习版。
- 决策账本。
- 引用附录。
- 被隐藏内容清单。

## 10. Agent / Workflow 架构

完美版需要 durable workflow，而不是一次性脚本。

### 10.1 工作流引擎

推荐：

- Temporal：处理长任务、重试、恢复、幂等、跨服务 workflow。
- LangGraph：处理 LLM agent graph、human-in-the-loop、持久化 checkpoint。

Temporal 官方文档强调 crash-proof / durable execution；LangGraph durable execution 文档强调 workflow 在关键点保存进度、可从中断处恢复，适合 human-in-the-loop 和长 LLM 任务。

Sources:

- https://docs.temporal.io/
- https://docs.langchain.com/oss/python/langgraph/durable-execution

### 10.2 Agent 分工

```text
Ingestion Workflow
  - Source Manager
  - Parser Ensemble Agent
  - Parser QA Agent

Knowledge Compilation Workflow
  - Chunking Agent
  - Entity/Relation Extractor
  - Claim Extractor
  - Ontology Normalizer
  - Graph Builder

Integration Workflow
  - Candidate Generator
  - Evidence Retriever
  - Alignment Judge
  - Contradiction Detector
  - Decision Explainer

Compression Workflow
  - Summary Tree Builder
  - Compression Optimizer
  - Coverage Auditor
  - Report Writer

Review Workflow
  - Teacher Feedback Interpreter
  - Patch Applier
  - Version Manager
  - Re-evaluator
```

### 10.3 Human approval gates

必须暂停等待教师确认的情况：

- high teaching risk merge/remove。
- source conflict。
- citation coverage below threshold。
- protected fact dropped。
- compression target cannot be met without losing required facts。

## 11. 模型层

### 11.1 模型职责分离

| 职责 | 模型类型 |
|---|---|
| OCR / layout | Docling / PaddleOCR / VLM |
| text embedding | BGE-M3 / domain embedding |
| sparse embedding | BGE-M3 sparse / SPLADE |
| visual retrieval | ColPali / ColQwen |
| rerank | BGE reranker / cross-encoder |
| extraction | structured LLM |
| judge | stronger structured LLM / model ensemble |
| summary | long-context LLM + verification |
| audit | separate LLM + rules |

### 11.2 模型治理

每次调用记录：

- provider。
- model。
- version。
- prompt version。
- schema version。
- input artifact hashes。
- output hash。
- latency/cost。
- validation result。

所有模型输出进入 `model_outputs` 表，不直接写主图谱；通过 validator 后才成为 canonical graph mutation。

## 12. 评估系统

完美版必须自带 eval，不然“高完成度”无法证明。

### 12.1 Gold set

建立四类 gold data：

- gold retrieval queries：问题 -> 应命中教材/页码/chunk。
- gold alignment pairs：节点对 -> merge/keep/link/remove。
- gold summary claims：章节 -> 必须保留 facts。
- gold teacher review cases：教师修改 -> 系统应如何更新。

### 12.2 指标

| 层 | 指标 |
|---|---|
| Parser | page extraction rate, OCR confidence, reading-order score, table structure score |
| Retrieval | recall@5/10, MRR, source diversity, noisy hit rate |
| Rerank | NDCG@10, gold page hit rate |
| Extraction | entity precision/recall, relation precision, claim support rate |
| Alignment | merge precision, keep precision, false merge rate, false remove rate |
| Compression | target pass, protected fact retention, citation coverage, graph connectivity |
| RAG | faithfulness, answer relevance, context precision/recall |
| Human review | teacher acceptance rate, override rate, time to approve |

RAGAS 可用于 faithfulness、context precision/recall 等 RAG 指标；系统还应自定义 alignment/compression 指标。

Source: https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/

### 12.3 自动审计

每次生成报告前运行：

```text
schema_validation
source_citation_validation
claim_support_validation
protected_fact_validation
compression_constraint_validation
graph_connectivity_validation
teacher_gate_validation
copyright_boundary_validation
```

任何 fail 都不能进入 published version，只能进入 draft。

## 13. 服务与 API 架构

### 13.1 服务拆分

```text
api-gateway
auth-service
project-service
asset-service
parser-service
index-service
retrieval-service
graph-service
alignment-service
compression-service
review-service
rag-service
report-service
evaluation-service
audit-service
notification-service
```

### 13.2 API 形态

核心 API：

- `POST /projects`
- `POST /projects/{id}/sources`
- `POST /projects/{id}/runs/parse`
- `POST /projects/{id}/runs/compile-graph`
- `POST /projects/{id}/runs/integrate`
- `POST /projects/{id}/runs/compress`
- `GET /projects/{id}/graph?version=...`
- `GET /projects/{id}/decisions`
- `POST /projects/{id}/decisions/{decision_id}/review`
- `POST /projects/{id}/rag/query`
- `GET /projects/{id}/reports/{version}`
- `GET /projects/{id}/evals/{run_id}`

### 13.3 前端

前端不只是图谱页面，而是完整工作台：

- Source workspace：教材源、解析状态、parser quality。
- Evidence explorer：页码、chunk、图表、OCR、解析差异。
- Graph studio：Evidence Graph / Teaching Graph 切换。
- Decision review：merge/keep/remove/link/conflict queue。
- Compression planner：目标比例、保护策略、章节权重。
- Report editor：精华教材、引用、隐藏内容清单。
- Eval dashboard：质量指标和失败项。

## 14. 可观测性与稳定性

### 14.1 OpenTelemetry

OpenTelemetry 是 vendor-neutral observability framework，支持 traces、metrics、logs。完美版每个 workflow step 都要打 trace：

- parse step。
- embedding batch。
- retrieval query。
- rerank call。
- LLM extraction。
- LLM judge。
- graph mutation。
- compression run。
- report generation。

Source: https://opentelemetry.io/docs/

### 14.2 关键指标

- task success rate。
- parser fallback rate。
- model schema failure rate。
- unsupported claim rate。
- false merge audit rate。
- average teacher review time。
- compression constraint failure rate。
- retrieval recall regression。
- graph version publish failure。

### 14.3 稳定性机制

- 幂等 task id。
- artifact hash cache。
- retry with exponential backoff。
- dead-letter queue。
- model provider fallback。
- prompt/model canary。
- rollback to previous graph version。
- draft/published 分离。
- long-running task checkpoint。

## 15. 权限、安全和版权边界

完美版默认多租户：

- tenant/project/user role。
- source-level ACL。
- teacher/reviewer/admin roles。
- private source never exposed in public artifact。
- public report only contains allowed excerpts。
- audit log records export/download。

医学边界：

- 不做诊断、处方、真实患者处理建议。
- RAG 只回答教材整合与教学解释。
- 超出教材范围拒答。

版权边界：

- 原教材和全量 chunks 私有。
- public demo 使用合成数据。
- 引用只展示短摘录和页码。

## 16. 数据版本与可回滚

每个项目至少有：

```text
source_version
parse_version
index_version
graph_version
decision_version
compression_version
report_version
eval_version
```

发布规则：

- draft graph 可由模型自动生成。
- reviewed graph 需要教师/管理员批准。
- published report 必须通过 eval gates。
- 任意版本可以 diff 和 rollback。

## 17. 完美版交付物

系统最终输出应包括：

1. 多教材 Evidence Graph。
2. 教学 Teaching Graph。
3. 30% 精华教材。
4. merge/keep/remove/link/conflict 决策账本。
5. 引用附录。
6. 被隐藏内容清单。
7. 教师审阅记录。
8. 质量评估报告。
9. 可交互 Web 工作台。
10. 可导出的 Markdown / PDF / JSON / GraphML / CSV。

## 18. 从当前 P0 到完美版的迁移路径

### Phase A: 架构地基

- 把当前 `pointpoint_demo.json` 拆成 canonical artifacts。
- 引入 Postgres + object storage。
- 引入 task workflow 和 artifact version。
- 建立 schema registry。

### Phase B: 解析与索引

- Parser ensemble。
- Page image rendering。
- Unstructured/Docling/PP-StructureV3 解析。
- OpenSearch + vector DB + visual retrieval。

### Phase C: 图谱与对齐

- Graph DB。
- Entity/relation/claim extraction。
- Ontology normalizer。
- Alignment engine。
- Decision ledger。

### Phase D: 压缩与审阅

- Summary tree。
- Compression optimizer。
- Teacher review workflow。
- Report generator。
- Version diff/rollback。

### Phase E: 评估与生产化

- Gold set。
- Eval runner。
- Observability。
- Security/ACL。
- CI/CD。
- Canary model routing。

## 19. 最终技术选型建议

如果目标是“稳定完成度极高”，建议：

| 层 | 推荐 |
|---|---|
| API | FastAPI / Python |
| Workflow | Temporal + LangGraph |
| Metadata DB | Postgres |
| Object Storage | S3-compatible |
| Full-text | OpenSearch |
| Vector DB | Milvus 或 Qdrant |
| Graph DB | Neo4j |
| Parser | Docling + Unstructured + PaddleOCR PP-StructureV3 + pypdf fallback |
| Visual retrieval | ColPali/ColQwen |
| Embedding | BGE-M3 + domain fine-tuned embedding |
| Rerank | BGE-reranker-v2-m3 + stronger cross-encoder |
| LLM | structured-output capable frontier model + cheaper audit/fallback model |
| Eval | RAGAS + custom graph/compression eval |
| Observability | OpenTelemetry |
| Frontend | React + G6/Cytoscape/graph canvas + decision review UI |

## 20. 关键判断

上一版“轻量增强方案”的正确性在于：先保证可落地。

这一版“完美方案”的关键变化是：

- 从 JSON payload demo 升级为版本化知识编译系统。
- 从单解析器升级为 parser ensemble。
- 从单层 RAG 升级为多模态、多索引、多跳检索。
- 从规则化决策升级为可审计 decision proof。
- 从摘要压缩升级为约束优化式精华教材生成。
- 从本地反馈升级为 durable human-in-the-loop workflow。
- 从能跑升级为能证明质量、能回滚、能持续改进。

如果我们追求“稳定完成度极高”，真正的北极星不是模型多强，而是：

**每个输出都能回源，每个决策都能解释，每个压缩都能证明，每个错误都能定位，每个版本都能恢复。**
