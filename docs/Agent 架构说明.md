# Agent 架构说明

## 架构结论

PointPoint 采用“模块化单 orchestrator + 可扩展 agents”的架构。P0 赛程只有 5 小时，直接运行复杂多 Agent 协作会增加状态同步、调试和成本风险。因此系统实现上以一个稳定 orchestrator 调度多个可替换模块，文档和 artifact 边界按 Agent 职责划分，后续可以把任一模块升级为独立 Agent。

这种设计能同时满足两点：

- 评审看到清晰的 Agent 分工、数据流和人工反馈闭环。
- 实现保持稳定、可缓存、可降级，适合现场演示。

## Orchestrator 数据流

```mermaid
flowchart LR
  O["PointPoint Orchestrator"] --> P["Parser Agent"]
  O --> I["Image Inventory Agent"]
  O --> G["Graph Builder Agent"]
  O --> A["Alignment Compression Agent"]
  O --> R["Citation RAG Agent"]
  O --> T["Teacher Feedback Agent"]
  O --> W["Report Writer Agent"]
  P --> G
  I --> G
  G --> A
  A --> R
  A --> T
  T --> A
  A --> W
  R --> W
```

Orchestrator 的职责是控制输入输出路径、缓存 artifact、维护状态版本、把教师反馈转为结构化变更，并触发图谱和报告刷新。当前生产入口落在 `server/main.py`：FastAPI 把上传、任务、图谱读取、RAG 和反馈接口统一暴露为常驻 API 服务，后台仍调用这些 Agent 边界内的脚本/服务函数。

Orchestrator 不绑定固定教材集合。第一版测试通过 `--include-books 局部解剖学,病理学` 收窄输入，验证局部解剖学和病理学两本书的案例；产品形态仍是用户输入任意教材后生成知识图谱。

## 状态与数据库设计

PointPoint 的 P0 数据库不是一个全量图数据库，而是三层持久化：

1. **SQLite control plane**：`projects`、`textbooks`、`tasks`、`feedback` 记录项目归属、上传文件、后台任务、教师反馈日志。
2. **SQLite audit plane**：`project_artifacts`、`rag_query_logs`、`feedback_messages` 记录每次图谱生成的关键 artifact、RAG 查询 pipeline、教师与系统反馈消息。
3. **Runtime artifacts**：每个项目的图谱、原子知识点、图片 metadata、整合决策、压缩统计、报告状态写入 `runtime/artifacts/{project_id}/`，由 `projects.payload_path` 指向当前版本。
4. **Project retrieval index**：每个项目在 `runtime/artifacts/{project_id}/source/` 下生成 `retrieval_index.sqlite` 和 `retrieval_aliases.json`，承接 RAG 的 chunk 索引、BM25/alias 检索和可选 embedding 缓存。

这种设计对应赛题的核心链路：上传教材、建立结构化数据、构建图谱、建立 RAG 索引、问答引用来源、教师反馈修改结果。没有把图谱本体强行拆进关系型表，是因为 P0 阶段图谱 schema、整合决策字段和报告统计仍在快速迭代；artifact-first 更容易保持前端、RAG、报告和评审复现的一致性。

工程边界也明确：当前 SQLite 适合黑客松 P0 和小规模公网 demo；如果扩展为长期多租户系统，应将 control plane 迁移到 PostgreSQL/MySQL，将教材文件与图片资产迁移到对象存储，将 RAG 索引迁移到 FAISS/Chroma/Qdrant 等向量库，并增加真实登录、审计日志、限流和上传安全扫描。

## Parser Agent

职责：

- 读取 PDF / Markdown / TXT。
- 输出 page-aware chunk。
- 保存教材名、页码、chunk id、文本和字数。
- 过滤空页、目录噪声、封面版权噪声。
- 调用图片清单能力，为每个 PDF image object 生成 metadata 节点。
- 通过输入目录和 include/exclude 过滤控制本轮教材范围，不把具体教材名写死在 Agent 逻辑中。

P0 artifact：

- `data/textbook_manifest.json`
- `data/textbook_chunks.jsonl`
- `data/textbook_manifest_smoke.json`
- `data/textbook_chunks_smoke.jsonl`
- `data/textbook_images.jsonl`
- `data/textbook_images_manifest.json`

API artifact：

- 上传文件保存在 `runtime/uploads/{project_id}/`。
- 项目私有 chunks/manifest/image inventory 保存在 `runtime/artifacts/{project_id}/source/`。
- 生成后的图谱 payload 保存在 `runtime/artifacts/{project_id}/pointpoint_demo.json`。
- `project_artifacts` 表登记 source chunks、manifest、image inventory、graph payload、retrieval index、retrieval aliases 和 section summary tree，评审可通过 `/api/projects/{project_id}/artifacts` 查看。

设计取舍：

- P0 优先 PDF 稳定性，不追求复杂版面理解。
- 页码级 citation 比完美章节识别更重要。
- 图片默认只抽 metadata，不导出教材原图，避免公开版权风险。

## Image Inventory Agent

职责：

- 枚举每一页 PDF 的 image XObject。
- 为每张图片生成 `image_figure` 节点。
- 记录教材、页码、图片序号、对象名、格式、尺寸、字节数。
- 在受控 runtime 中导出可直接保存的 JPEG/JP2/JBIG2 原图资产，并通过权限检查后的 API 展示。
- 记录 OCR/VLM 状态，为后续图像理解 worker 留下可追踪状态。
- 建立图片与同页知识点的 `same_page_evidence` 关系。

P0 artifact：

- `data/textbook_images.jsonl`
- `data/textbook_images_manifest.json`
- `web/data/pointpoint_demo.json` 的 `atomic.imageFigures`。

设计取舍：

- 公开 payload 不包含图片 bytes；私有 runtime 可导出和服务原图资产。
- OCR/VLM 不在无密钥环境中伪造结果；未配置模型时明确标记 `not_configured`。

## Graph Builder Agent

职责：

- 从每本教材 chunk 中抽取原子知识点。
- 从每本教材图片 metadata 中生成图片节点。
- 从原子层聚合核心概念。
- 建立章节、概念、机制、属性节点。
- 建立层级、前置、因果、同义、对照等关系。
- 为每个节点和边保留 source chunk。

P0 artifact：

- `web/data/pointpoint_demo.json` 的 `books` 与 `graph` 区块。
- `web/data/pointpoint_demo.json` 的 `atomic.knowledgePoints`、`atomic.imageFigures` 与 `atomic.edges` 区块。
- 可扩展拆分：`web/data/books.json`、`web/data/per_book_graphs.json`。

设计取舍：

- 默认每章 8-20 个核心概念。
- 原子层先覆盖每条可教学知识点和每张图片 metadata，再从原子层聚合少量核心概念供界面默认展示。
- 同名词先进入 alias，存在语义差异才拆分为独立节点。

## Alignment Compression Agent

职责：

- 生成跨教材候选相似节点。
- 判断 `merge`、`keep`、`remove`。
- 输出理由、confidence、affected nodes、result node。
- 计算内容压缩比和图谱压缩比。
- 保证压缩后内容不超过 30% 且不破坏教学完整性。

P0 artifact：

- `web/data/pointpoint_demo.json` 的 `integration` 与 `graph` 区块。
- 可扩展拆分：`web/data/alignment_candidates.json`、`web/data/integration_decisions.json`、`web/data/integrated_graph.json`。

设计取舍：

- 不让 LLM 暴力比较所有节点对，先用 alias、关键词、章节邻近和关系上下文缩小候选。
- `remove` 不是真删除，而是从核心图谱隐藏并保留可恢复来源。
- 置信度低的决策进入教师复核队列。

## Citation RAG Agent

职责：

- 基于 chunk 索引执行教材检索。
- 返回 top-5 引用证据。
- 生成带教材名、页码和 chunk id 的回答。
- 证据不足时拒答。

P0 artifact：

- `web/data/pointpoint_demo.json` 的 `rag` 与 `chunks` 区块。
- 可扩展拆分：`web/data/rag_index.json`。
- API 形态：`POST /api/projects/{project_id}/rag/query` 返回 `query_log`，`GET /api/projects/{project_id}/rag/logs` 可查看历史问题、retriever、citation 数量和 pipeline。

设计取舍：

- P0 采用 SQLite FTS5/BM25 + alias/RRF + payload fallback，embedding、reranker 和向量库作为可插拔增强。
- 赛题推荐 FAISS/ChromaDB，但不强制唯一实现；当前文档中明确把 SQLite FTS5 作为比赛版稳定 fallback，并保留升级到向量库的路径。
- RAG 只回答教材整合与教学解释问题，不回答临床诊断、处方或真实患者问题。

## Teacher Feedback Agent

职责：

- 把教师自然语言或按钮操作转成结构化变更。
- 支持保留、拆分、重新合并、修改摘要、修改理由。
- 更新决策状态和图谱。
- 保存反馈日志，方便报告说明人工干预。

P0 artifact：

- `web/data/pointpoint_demo.json` 中每条决策的 `feedbackHistory`。
- 可扩展拆分：`web/data/teacher_feedback_log.json`。
- 更新后的 `integration` 与 `graph` 区块。
- API 形态：`POST /api/projects/{project_id}/feedback` 会写入 SQLite `feedback` 和 `feedback_messages` 表，并同步更新项目 runtime artifact；`GET /api/projects/{project_id}/feedback/messages` 返回教师/system 消息流。

设计取舍：

- 教师反馈不直接覆盖原结果，而是追加 patch 和状态。
- 冲突反馈标记 `needs_review`，由教师确认后生效。

## Report Writer Agent

职责：

- 汇总解析统计、图谱统计、压缩比、决策摘要、教师反馈和典型案例。
- 生成 `report/整合报告.md`。
- 把报告中的数字与 `web/data/pointpoint_demo.json` 的 `report`、`integration`、`graph`、`atomic` 区块或后续拆分的 `web/data/report_state.json` 对齐。

P0 artifact：

- `web/data/pointpoint_demo.json` 的 `report` 区块。
- 可扩展拆分：`web/data/report_state.json`。
- `report/整合报告.md`

设计取舍：

- 报告必须可由系统重算，不依赖人工临场编数字。
- 第一版案例先从局部解剖学和病理学中选择 3-5 个高置信、有跨书引用、教学价值明确的整合决策。

## 为什么不是全量多 Agent

复杂多 Agent 适合长期项目，但现场 P0 存在三个风险：

1. 状态一致性风险：多个 Agent 同时改图谱和报告，容易产生数据不一致。
2. 调试风险：API、token、异步调用和失败重试会占用演示时间。
3. 证据风险：评审更关心可解释数据流、artifact 和可复现结果，而不是 Agent 数量。

因此 P0 用单 orchestrator 控制状态，以 Agent 职责划分模块边界。后续如需扩展，可把 Parser、Alignment、RAG 或 Report Writer 单独拆成后台 worker 或外部 Agent。

## 人机协同闭环

系统默认把 AI 输出视为“建议”，教师是最终审阅者。每条整合决策包含理由、置信度、引用和反馈状态。教师修改后，系统保留原始决策、教师 patch 和新状态，确保整合过程可追溯。

## 安全与边界

- 所有回答和报告都引用教材来源。
- 无来源不回答，来源冲突则提示需要教师判断。
- 不生成诊断、处方、用药建议或真实患者处理建议。
- 公开部署不暴露教材 PDF 和完整 extracted chunks。
