# PDF RAG Agent Architecture Scout

Date: 2026-05-10

## Conclusion First

这次黑客松最值得押的不是普通“教材问答”，而是一个有证据链的教材理解 agent：

**MedReason Atlas = PDF 解析缓存 + 混合检索/重排 + agent 控制流 + 引用审计 + 机制链/概念图/图文导航。**

原因：

- 当前本地已经有 7 本教材、`5639` 个 page-aware chunks，以及可运行的关键词检索 baseline。
- 关键词 baseline 能保命，但会被目录页、术语同义词、跨教材问题和表格/图像内容拖垮。
- 可靠性来自控制流和审计，不来自“把所有 chunk 塞给模型”。
- 最像 agent 的部分应该是：判断题目是否在教材内、规划子查询、跨教材召回、重排、生成、逐 claim 审计、必要时拒答或要求补充证据。

## Current Local Baseline

本地已确认：

- `textbooks/` 下有 7 本 PDF。
- `data/textbook_chunks.jsonl` 有 `5639` 行。
- `data/textbook_manifest.json` 显示默认 chunk 配置是 `chunk_size=900`、`overlap=120`。
- `scripts/extract_textbook_chunks.py` 用 `pypdf` 抽取文本并保留 `book/page/chunk_index`。
- `scripts/search_textbook_chunks.py` 是依赖少、可离线跑的关键词检索，适合保底，但不是最终检索层。

## Borrowable External Architectures

### 1. RAG-Anything: 借“多模态文档处理总线”，不要现场全量搬运

可借鉴点：

- 文档解析 -> 内容分析 -> 知识图谱 -> 智能检索的多阶段 pipeline。
- 把文本、图片、表格、公式分给不同处理器。
- 支持 MinerU、Docling、PaddleOCR 等 parser 配置。

对本项目的用法：

- 不建议在 5 小时现场重装完整 RAG-Anything 依赖链，风险太高。
- 可以借它的架构思想：给每个 chunk 增加 `type=text/table/figure_hint`、`book`、`page`、`section`、`source_span`，把“图文导航”当成单独 retrieval path。
- 如果题目明确要求图表/扫描 PDF，再考虑 MinerU/Docling/PaddleOCR 其中一个，不要三个都接。

Source:
- https://github.com/HKUDS/RAG-Anything

### 2. LightRAG: 借“向量 + 图”的跨教材机制图，不要一上来做完整 KG

可借鉴点：

- LightRAG 强调知识图谱探索、RAG 查询、API/Web UI，并推荐 embedding + reranker。
- 它的要求比传统 RAG 高：索引阶段要做 entity-relationship extraction，查询阶段要更强模型。

对本项目的用法：

- 现场不要追求完整自动 KG。
- 做一个轻量“教材机制图”：节点是医学概念/机制步骤，边是 `causes/part_of/supports/contrasts/prerequisite`，每个节点绑定教材页码。
- 机制链模式只需要生成 `病因 -> 细胞/组织变化 -> 生理功能变化 -> 表现 -> 教材证据`，就能体现 LightRAG/GraphRAG 思想。

Source:
- https://github.com/HKUDS/LightRAG

### 3. RAGFlow / DeepDoc: 借“深文档理解 + 可视化 chunk + grounded citations”

可借鉴点：

- RAGFlow 定位是 RAG engine + Agent 能力，强调 complicated formats、template-based chunking、grounded citations、multiple recall + fused reranking。
- DeepDoc 侧有 OCR、layout/table recognition、table auto-rotation 等能力。

对本项目的用法：

- RAGFlow Docker 栈太重，不适合作为现场主依赖。
- 借它的产品设计：检索结果可视化、chunk 可干预、回答旁边显示关键引用。
- 页面上做“证据卡”比只显示最终答案更能让评委相信系统。

Sources:
- https://github.com/infiniflow/ragflow
- https://github.com/infiniflow/ragflow/blob/main/deepdoc/README.md

### 4. LangGraph: 最适合做“可靠 agent 控制流”

可借鉴点：

- 官方 agentic RAG 示例把 retriever 作为 tool，并让 agent 决定是否检索。
- LangGraph 的节点/条件边适合实现“检索不足 -> 改写查询 -> 再检索 -> 生成 -> 审计 -> 修订/拒答”。

对本项目的用法：

建议图：

```mermaid
flowchart TD
  A["User query"] --> B["Classify: textbook-in / textbook-out / audit / map / figure"]
  B --> C["Plan subqueries by book/domain"]
  C --> D["Hybrid retrieve: BM25 + semantic + filters"]
  D --> E["Rerank and diversify by book/page"]
  E --> F{"Enough evidence?"}
  F -- "no" --> G["Rewrite query or ask clarification"]
  G --> D
  F -- "yes" --> H["Generate grounded answer"]
  H --> I["Claim auditor"]
  I --> J{"Unsupported claims?"}
  J -- "yes" --> K["Revise or refuse with evidence boundary"]
  J -- "no" --> L["Answer + citations + evidence cards"]
```

Source:
- https://docs.langchain.com/oss/python/langgraph/agentic-rag

### 5. LlamaIndex: 适合快速拼“每本教材一个工具”的 multi-document agent

可借鉴点：

- LlamaIndex 明确把 RAG pipeline 当成 agent tool。
- 它的 multi-document/query-engine 思路适合“每本教材一个检索工具 + 一个总控 agent”。

对本项目的用法：

- 如果现场更偏快速 demo，用 LlamaIndex 的 mental model：`局解工具`、`生理工具`、`病理工具`、`微生物工具`、`传染病工具`、`病生工具`。
- 总控 agent 先选工具，再整合答案。
- 这比一个大 vector store 更容易展示“跨教材”。

Source:
- https://developers.llamaindex.ai/python/framework/

### 6. Haystack: 适合把 ingestion/query 明确拆成可测 pipeline

可借鉴点：

- Haystack pipelines 支持 branch/loop/async 和 agentic pipelines。
- 它的 DAG/component 思维适合把 PDF 处理、清洗、索引、检索、生成、审计拆开。

对本项目的用法：

- 不一定引 Haystack 依赖，但要借它的工程纪律：ingestion pipeline 和 query pipeline 分离。
- 这可以避免每次用户提问重新解析 PDF。

Source:
- https://docs.haystack.deepset.ai/docs/pipelines

### 7. Docling / Marker / Unstructured: PDF parser 升级候选

候选优先级：

1. **Docling**：适合结构化解析，支持 page layout、reading order、table structure、formulas、image classification。
2. **Marker**：适合快速转 Markdown/JSON/chunks，支持多语言、表格、公式、图片、去页眉页脚，但 license/商用边界要注意。
3. **Unstructured**：适合针对 PDF 表格抽取，`partition_pdf(..., infer_table_structure=True, strategy="hi_res")` 是表格场景可借鉴配置。

对本项目的用法：

- MVP 仍用现有 `pypdf`。
- 只在题面明确要求“表格/图像/扫描/版面”时接一个 parser。
- 不要现场同时比较多 parser，除非题目就是文档解析 benchmark。

Sources:
- https://github.com/docling-project/docling
- https://github.com/datalab-to/marker
- https://unstructured.readthedocs.io/en/latest/best_practices/table_extraction_pdf.html

### 8. ColPali / Visual Document Retrieval: 图文页检索的加分项，不是 MVP

可借鉴点：

- ColPali 直接把 PDF 页面当视觉对象检索，适合页面布局、图表、公式密集文档。

对本项目的用法：

- 当前只做“图文导航”轻量版：从文本附近的“图/表/示意图/分类”关键词定位页码。
- 如果现场给了 VLM/视觉 embedding 条件，再做 page image retrieval。

Source:
- https://arxiv.org/abs/2407.01449

### 9. Qdrant Hybrid Search + Reranking: 检索层应采用的质量模式

可借鉴点：

- 先用 dense + sparse 检索召回，再用 RRF/late-interaction/cross-encoder 重排。
- 重排只跑在候选集上，能平衡质量和延迟。

对本项目的用法：

- 现场本地简化版：
  - sparse: SQLite FTS5/BM25 或当前关键词 scorer。
  - dense: ModelScope/Qwen/BGE embedding，如果 token/模型可用。
  - fusion: RRF。
  - rerank: BGE/Qwen reranker 或 LLM 小批量 relevance grading。
- 对医学教材尤其重要，因为“肺炎链球菌”“休克”“炎症介质”等精确术语需要 sparse，跨书机制解释需要 dense。

Source:
- https://qdrant.tech/documentation/tutorials-search-engineering/reranking-hybrid-search/

### 10. RAGAS: 现场自测和答辩证据

可借鉴点：

- RAGAS 有 context precision、context recall、faithfulness、response relevancy、tool-call accuracy、agent goal accuracy 等指标。
- Faithfulness 的核心是把回答拆成 claims，并检查 claims 是否被 retrieved context 支持。

对本项目的用法：

- 不一定接完整 RAGAS 依赖。
- 直接实现轻量 claim audit：把答案拆成 5-10 条 claim，每条标注 `supported / weak / not found` 和教材页码。
- 这既是功能，也是可靠性展示。

Sources:
- https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/
- https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/

## Local Codex Skills Worth Reusing

### `pdf` / `scientific-pdf`

用途：

- PDF 页数、文本、表格、页面渲染检查。
- 当前 `pypdf` baseline 已经匹配该技能建议，但后续如果做图文导航，需要补页面渲染或图片对象检查。

### `agency-agents`

可借角色：

- `software-architect`：控制“不要架构飞天”，所有抽象都要有取舍。
- `workflow-architect`：把 agent 流程拆成可测试的状态机。
- `model-qa-specialist`：把 claim audit、检索评测、拒答边界做成产品亮点。

注意：

- `agency-agents` 是 prompt/role library，不是运行时 agent 框架。

### repo-local `evidence-gate` / `memory-update`

用途：

- 每次声称“可用”前，记录真实检索、构建或截图证据。
- 黑客松现场尤其要记录：哪些查询命中、哪些拒答、哪些引用可追溯。

## Recommended Build Shape For Tomorrow

### Minimum Reliable Version

Backend:

- `ingest`: 读取 `data/textbook_chunks.jsonl`，建立 SQLite FTS5 或内存 BM25。
- `retrieve(query, book_filter=None)`: top-k + book/page metadata。
- `answer(query)`: 检索 -> prompt -> 只基于证据回答 -> 返回 citations。
- `audit(answer_or_note)`: 拆 claim -> 对每个 claim 检索证据 -> 标注支持状态。

Frontend:

- 左侧问题输入和模式切换：`机制链 / 教材问答 / 答案审计 / 概念地图 / 图文导航`。
- 右侧证据卡：书名、页码、片段、支持的 claim。
- 底部安全边界：教材外问题显示“未在指定教材中找到充分依据”。

### Strong Version

加三件事：

1. Hybrid retrieval: BM25 + embedding + RRF。
2. Rerank: BGE/Qwen reranker 或 LLM relevance grading。
3. Mechanism graph: 输出节点和边，每个节点绑定 citations。

### Stretch Version

只在题面要求时加：

- Docling/Marker/Unstructured 解析表格。
- 图/表页码定位。
- ColPali/page-image retrieval。
- LightRAG/RAG-Anything 全框架尝试。

## Decision Recommendation

如果明天题面只说“基于 PDF 做学习助手/问答”：

> 先做引用可信问答 + 幻觉防火墙，再包装成 MedReason Atlas。

如果题面说“病例/机制/解释”：

> 直接做机制链 agent，检索只作为底层工具。

如果题面说“教材测试材料/出处/评分”：

> 优先做检索质量、页码引用、拒答和 claim audit。

如果题面说“图表/表格/图片”：

> 先用轻量图文导航定位页码，再决定是否接 Docling/Marker/Unstructured。

