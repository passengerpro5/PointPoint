# Worker 4 下半场工程指导：报告、Agent 文档与最终 QA

Date: 2026-05-10
Owner: Worker 4 / Docs + QA
Scope: `report/整合报告.md`、`docs/Agent 架构说明.md`、`docs/系统设计.md`、`README.md`、最终 QA 与证据回填。

## 0. 结论先行

下半场 Docs/QA 的目标不是继续扩功能，而是把已经实现的能力写成评审能直接验证的证据链：

- `report/整合报告.md` 要从模板改成当前两本书案例报告，所有数字从 payload / smoke 结果读取，不手编。
- `docs/Agent 架构说明.md` 要证明 PointPoint 是有 Agent 架构、有取舍、有闭环、有基准验证的系统，不是普通前端 demo。
- `docs/系统设计.md` 要补 API 请求/响应例子，让评审和 QA 能照着 curl 复现。
- `README.md` 要把公网运行方式、public/private payload 边界、敏感文件禁入规则放到显眼位置。
- 最终 QA 要覆盖语法、JSON、API、浏览器、公开仓库敏感文件、报告数据一致性和 CDN 风险。

评分上，文档完整性 15 分、Agent 架构 20 分、代码质量与工程规范 17 分，合计 52 分。Docs/QA 的收益很高：只要把事实写清楚、证据补齐、风险边界讲准，就能比继续堆不稳定功能更稳。

## 1. 输入与事实口径

Worker 4 写文档时以这些文件为事实源：

- 下半场路线：`docs/research/second-half-development-plan-2026-05-10.md`
- Agent 现状：`docs/Agent 架构说明.md`
- 系统接口与数据流：`docs/系统设计.md`
- 需求和验收标准：`docs/需求分析.md`
- 报告模板：`report/整合报告.md`
- 证据状态：`docs/ops/evidence-index.md`
- 风险状态：`docs/ops/risk-register.md`
- 运行入口：`README.md`
- 私有统计只读：`web/data/pointpoint_demo.json`

当前私有两书 payload 的核心统计：

```text
books = 2
book names = 局部解剖学, 病理学
graph.nodes = 31
graph.edges = 17
integration.decisions = 31
decision actions = merge 20, keep 8, remove 3
atomic.stats.knowledge_points = 17234
atomic.stats.image_figures = 6364
atomic.stats.atomic_edges = 13354
integration.stats.original_nodes = 23598
integration.stats.integrated_nodes = 28
integration.stats.graph_compression_ratio = 0.0012
integration.stats.content_compression_ratio = 0.0054
integration.stats.target_ratio = 0.3
integration.stats.target_met = true
chunks = 48 short citation chunks in compact payload
```

严禁把 `web/data/pointpoint_demo.json` 当 public payload 推到公开仓库。文档中可以引用统计数字，但不要粘贴真实教材全文、完整 chunk、PDF 图片或大段教材摘录。

## 2. 为什么文档 / Agent / 工程规范是高分项

评分口径要在最终文档里反复对齐：

- 文档 15 分：评审需要看到需求分析、系统设计、Agent 架构、运行说明、整合报告、限制说明和可复现路径。文档不完整会让已实现功能失分。
- Agent 架构 20 分：赛题不是单页 RAG，而是多教材解析、知识图谱、跨教材整合、Citation RAG、教师反馈、报告生成的智能体系统。必须解释 orchestrator、模块化 agents、状态流和人工复核闭环。
- 代码与工程规范 17 分：目录结构、API、持久化、错误处理、公开/私有数据边界、部署配置、smoke 命令、敏感文件排除都属于工程规范。

下半场优先顺序：

1. 先把现有能力写成可验收、可复现、可解释的文档。
2. 再跑最终 QA，把证据写回 `docs/ops/evidence-index.md`。
3. 最后只记录剩余风险，不在提交前追求大规模新能力。

## 3. `report/整合报告.md` 补强指令

目标：把当前模板报告改成“PointPoint 当前两本书案例报告”。

### 3.1 必须替换的开头

当前文件开头仍写着“本报告是 PointPoint 系统报告模板”。要改为：

```markdown
# PointPoint 教材知识整合报告

本报告基于 PointPoint 当前两本书测试案例生成：`局部解剖学` 与 `病理学`。本轮报告用于验证“正常结构 -> 病理改变 / 病变定位”的跨教材整合链路，不代表系统只能处理这两本书。
```

随后补一段数据来源声明：

```markdown
统计来自当前私有 demo payload 与 smoke 结果；公开仓库只提交合成 public payload，不提交真实教材 PDF、完整 chunks 或私有 payload。
```

### 3.2 当前案例统计表

报告中必须有一张当前案例统计表，字段建议如下：

```markdown
| 指标 | 当前值 | 字段 / 证据来源 |
|---|---:|---|
| 输入教材 | 2 本 | `books` |
| 核心图谱节点 | 31 | `graph.nodes` |
| 核心图谱边 | 17 | `graph.edges` |
| 整合决策 | 31 | `integration.decisions` |
| merge / keep / remove | 20 / 8 / 3 | `integration.decisions[].action` |
| 原子知识点 | 17,234 | `atomic.stats.knowledge_points` |
| 图片 metadata | 6,364 | `atomic.stats.image_figures` |
| 原子边 | 13,354 | `atomic.stats.atomic_edges` |
| 整合前候选节点 | 23,598 | `integration.stats.original_nodes` |
| 整合后核心节点 | 28 | `integration.stats.integrated_nodes` |
| 图谱压缩比 | 0.12% | `integration.stats.graph_compression_ratio = 0.0012` |
| 内容压缩比 | 0.54% | `integration.stats.content_compression_ratio = 0.0054` |
| 目标压缩比 | 30% | `integration.stats.target_ratio = 0.3` |
```

注意：赛题要求是“不超过 30%”。当前内容压缩比是 0.54%，可以写“低于 30% 上限”，但不要夸成“医学内容只剩 0.54% 仍完整”。正确表述是：核心展示层被强压缩，原子层和 citation 仍保留来源，教师可回看和恢复。

### 3.3 30% 口径必须写清楚

报告要保留双指标定义：

```text
内容压缩比 = 整合后核心摘要字数 / 原始有效正文估算字数
图谱压缩比 = 整合后核心节点数 / 整合前候选节点数
```

补充边界：

- 原始有效正文排除封面、目录、版权页、空页、明显 OCR 噪声和重复出版信息。
- 30% 是核心展示层和报告摘要的压缩目标，不代表删除原子证据。
- `remove` 是从核心图谱隐藏，不是物理删除原文证据。
- 原子知识点和图片 metadata 仍保留在私有 artifact 中，用于追溯、RAG 和教师复核。

### 3.4 3-5 个案例

报告必须从“案例方向”改成“当前案例”。建议写 4 个：

1. 炎症：`decision-inflammation`，`merge`，confidence 0.94。说明病理学提供定义/形态变化，局部解剖学提供组织间隙、血供、淋巴回流等结构背景；合并为教学核心节点，但保留属性和来源。
2. 缺氧：`decision-hypoxia`，`merge`，confidence 0.76。说明从供氧/循环/组织损伤角度串联机制链，低于高置信阈值时适合教师复核。
3. 肺炎：`decision-pneumonia`，`merge`，confidence 0.75。说明疾病实体、病变表现和机制解释可作为专题节点，但要保留出处和局限。
4. 图片与同页知识点：`image_figure` metadata + `same_page_evidence`。说明 6,364 张图片 metadata 只公开统计和节点，不公开图片 bytes。
5. 可选：术语别名 / 粒度差异。说明 alias 先归并，语义不同则 `keep + link`，避免错误合并。

每个案例至少包含：

- 决策类型：`merge` / `keep` / `remove`
- 教学理由
- 引用 / 来源字段指向
- 教师复核点
- 对 30% 压缩或教学完整性的贡献

### 3.5 教师反馈案例

报告必须有一个真实可执行的反馈案例。推荐写：

```text
教师反馈：不要把“局部淋巴回流”直接合并进“炎症扩散”节点，它应作为解释病变定位的解剖前置知识保留。
系统动作：把相关决策从 merge 调整为 keep + link，保留两个节点并增加定位/影响关系；同时在 feedbackHistory 中记录教师理由。
验证接口：POST /api/projects/{project_id}/feedback
```

如果最终 smoke 使用 `decision-inflammation`，报告里就明确写这个决策 ID，并在 evidence 中记录 feedback 返回结果。

### 3.6 限制说明

限制不能含糊，必须写成评审可接受的边界：

- 当前公开 demo 使用合成 payload，真实教材统计只在私有环境验证。
- PDF 解析依赖文本抽取，扫描页、复杂表格和 OCR 噪声仍会影响质量。
- 图片当前以 metadata 节点为主，OCR/VLM 如果未配置，必须显示 `not_configured`，不能宣称已理解图片语义。
- RAG 回答只基于教材证据，不提供临床诊断、处方或真实患者建议。
- 当前公网部署如果没有持久卷，上传项目可能随实例重启丢失。

## 4. `docs/Agent 架构说明.md` 补强指令

目标：把它从“模块说明”升级成“Agent 架构得分文档”。

### 4.1 单 orchestrator 的取舍

现有结论是正确的：P0 用单 orchestrator 调度模块化 agents。要补充决策表：

```markdown
| 方案 | 优点 | 风险 | 当前选择 |
|---|---|---|---|
| 全量多 Agent 实时协作 | 表面更智能，角色更丰富 | 状态同步、成本、失败重试、调试时间高 | 不作为 P0 主线 |
| 单 orchestrator + 模块化 agents | 稳定、可缓存、artifact 可追踪、便于 QA | 需要在文档中明确 agent 边界 | P0 采用 |
| 后台 worker / task queue | 更适合长任务和生产扩展 | 需要更多部署组件 | P1 逐步拆分 |
```

关键句：

```text
PointPoint 的 Agent 价值不在“同时开很多聊天机器人”，而在把解析、原子图谱、跨书对齐、RAG、教师反馈和报告写成可追踪的智能工作流。
```

### 4.2 RAG pipeline

在 Citation RAG Agent 小节补当前实现：

- 索引来源：`chunks`、`atomic.knowledgePoints`、图谱 metadata。
- 检索：SQLite FTS5 / BM25、alias query expansion、RRF、fallback。
- 重排：source quality / lexical-vector hybrid。
- 返回：top-k citations、教材名、页码、chunk id、pipeline metadata。
- 合成：未配置 LLM 时返回 deterministic citation/template，`llm_synthesis=not_configured`。
- 已知问题：前言、版权页、目录噪声可能排在正文证据前，需要 front-matter/noise penalty。

建议补一段请求例子：

```http
POST /api/projects/default/rag/query
Content-Type: application/json

{
  "question": "炎症和局部组织反应有什么关系？",
  "top_k": 5
}
```

### 4.3 deterministic decision proof

新增小节“可解释整合决策 / Deterministic Proof”：

- 每条决策有 `decision_id`、`action`、`affected_nodes`、`result_node`、`reason`、`confidence`、`sources`、`teacher_status`。
- `merge` 需要说明哪些信息被合并、哪些来源被保留。
- `keep` 需要说明为什么不能合并。
- `remove` 需要说明为什么是噪声或低价值，并保留可恢复来源。
- 压缩统计由 `integration.stats` 提供，不写死在前端。
- 同一 payload 能重复生成同一报告数字，便于 QA 对账。

### 4.4 teacher review

新增小节“教师复核作为 Agent Gate”：

- AI 决策默认是建议，不是最终教材编辑结论。
- 低置信或高 teaching risk 决策进入 `pending` / `needs_review`。
- 教师反馈写入 SQLite `feedback` 表，并同步更新项目 runtime artifact。
- 公共 demo 禁止写入；私有项目允许 feedback。
- 保留原始决策、教师 patch、修改状态和时间。

### 4.5 benchmark / smoke 表格

Agent 文档必须补一个 smoke 表。建议写：

```markdown
| 验证项 | 命令 / 接口 | 期望 | 当前结果 |
|---|---|---|---|
| Python 语法 | `.venv/bin/python -m py_compile server/*.py scripts/*.py` | 无语法错误 | Pass |
| 前端语法 | `node --check web/app.js` | 无语法错误 | Pass |
| 私有 payload 构建 | `python3 scripts/build_pointpoint_demo.py --include-books 局部解剖学,病理学 ...` | 2 books / 31 decisions / target_met true | Pass |
| API health | `GET /api/health` | `ok=true` | 本地 Pass，公网待补 |
| Graph task | `POST /api/projects/{id}/tasks/generate-graph` | task succeeded | 本地 Pass |
| RAG | `POST /api/projects/{id}/rag/query` | 返回 citations + pipeline | 本地 Pass，排序待优化 |
| Feedback | `POST /api/projects/{id}/feedback` | 更新 decision 状态 | 本地 Pass |
| Public GitHub safety | `git add -n .` + sensitive scan | 不出现 PDF/chunks/private payload/runtime | Pass |
```

### 4.6 创新点与局限

创新点建议写 5 个：

- 原子层 + 核心展示层分离：既保留 17,234 个原子知识点，又让默认图谱保持可读。
- 图片 metadata 入图谱：6,364 张图片作为 `image_figure` 节点进入证据网络，公开默认 metadata only。
- merge / keep / remove 决策账本：压缩不是黑盒摘要，而是可审阅、可撤销的决策链。
- Citation RAG 与图谱联动：回答引用教材页码 / chunk，图谱节点也能回溯来源。
- 教师反馈闭环：教师能修改决策，系统保留原始状态和反馈记录。

局限建议写 5 个：

- 图片语义理解未配置时只做 metadata，不冒充 OCR/VLM。
- PDF 解析对扫描页、复杂表格、版式噪声敏感。
- RAG 仍需 noise penalty，避免前言/版权页排前。
- 当前公开 demo 是合成样例，私有教材统计不可直接公开。
- FastAPI public demo 仍需要平台鉴权、限流和持久化增强才能生产化。

## 5. `docs/系统设计.md` 补 API 请求 / 响应例子

目标：让 QA 不看源码也能执行端到端验证。

### 5.1 Health

```bash
curl "$BASE_URL/api/health"
```

期望响应：

```json
{
  "ok": true,
  "service": "pointpoint",
  "runtime_dir": "..."
}
```

### 5.2 创建项目

```bash
curl -X POST "$BASE_URL/api/projects" \
  -H "content-type: application/json" \
  -H "X-PointPoint-User: qa-worker" \
  -d '{"name":"qa-second-half-smoke"}'
```

期望字段：

```json
{
  "id": "project_id",
  "name": "qa-second-half-smoke",
  "owner_id": "qa-worker"
}
```

### 5.3 上传教材

Markdown / TXT smoke：

```bash
curl -X POST "$BASE_URL/api/projects/$PROJECT_ID/textbooks" \
  -H "X-PointPoint-User: qa-worker" \
  -F "file=@/tmp/pointpoint-smoke.md"
```

期望字段：

```json
{
  "id": "textbook_id",
  "filename": "pointpoint-smoke.md",
  "size_bytes": 489
}
```

### 5.4 启动图谱任务并轮询

```bash
curl -X POST "$BASE_URL/api/projects/$PROJECT_ID/tasks/generate-graph" \
  -H "content-type: application/json" \
  -H "X-PointPoint-User: qa-worker" \
  -d '{}'

curl "$BASE_URL/api/tasks/$TASK_ID" \
  -H "X-PointPoint-User: qa-worker"
```

期望状态：

```json
{
  "status": "succeeded",
  "result": {
    "graph_nodes": 3,
    "decisions": 3
  }
}
```

节点数量以实际 smoke 输入为准，不要求等于私有两书 payload。

### 5.5 读取图谱

```bash
curl "$BASE_URL/api/projects/$PROJECT_ID/graph" \
  -H "X-PointPoint-User: qa-worker"
```

期望字段：

```json
{
  "books": [],
  "graph": {
    "nodes": [],
    "edges": []
  },
  "integration": {
    "decisions": []
  },
  "atomic": {
    "stats": {}
  }
}
```

### 5.6 RAG 查询

```bash
curl -X POST "$BASE_URL/api/projects/$PROJECT_ID/rag/query" \
  -H "content-type: application/json" \
  -H "X-PointPoint-User: qa-worker" \
  -d '{"question":"炎症的基本病理变化是什么？","top_k":5}'
```

期望字段：

```json
{
  "answer": "...",
  "citations": [
    {
      "book": "...",
      "page": 85,
      "chunk_id": "...",
      "score": 0.0
    }
  ],
  "pipeline": {
    "retriever": "...",
    "reranker": "...",
    "llm_synthesis": "not_configured"
  }
}
```

### 5.7 教师反馈

```bash
curl -X POST "$BASE_URL/api/projects/$PROJECT_ID/feedback" \
  -H "content-type: application/json" \
  -H "X-PointPoint-User: qa-worker" \
  -d '{
    "decision_id": "decision-inflammation",
    "action": "keep",
    "comment": "保留局部淋巴回流作为炎症扩散的解剖前置知识。"
  }'
```

期望：

- 返回 `201` 或等价成功状态。
- `feedback` 表新增记录。
- 对应 decision 的 `teacher_status` / `feedbackHistory` 更新。
- 公共 default demo 写入应被拒绝，避免 public payload 被污染。

## 6. `README.md` 补强指令

README 要服务评审第一眼复现，建议在“启动生产 API 服务”前增加“公开演示”小节：

```markdown
## 公开演示

- GitHub: <最终公开仓库 URL>
- Deployed App: <最终公网 URL>
- API health: `<URL>/api/health`
- API docs: `<URL>/docs`

公开部署默认加载 `web/data/pointpoint_public_demo.json`，这是不含教材版权内容的合成样例。真实教材验证统计来自本地私有 payload，不会提交到公开仓库。
```

必须补 public/private payload 边界：

```markdown
| 文件 | 是否可公开 | 用途 |
|---|---|---|
| `web/data/pointpoint_public_demo.json` | 可公开 | 合成演示 payload |
| `web/data/pointpoint_demo.json` | 不公开，如果来自真实教材 | 私有两书统计与本地演示 |
| `data/textbook_chunks*.jsonl` | 不公开 | 完整教材正文 chunks |
| `data/textbook_images*.jsonl` | 不公开 | 完整图片 metadata 清单 |
| `textbooks/*.pdf` | 不公开 | 赛方 / 本地教材 |
| `runtime/` | 不公开 | 上传文件、SQLite、项目 artifact |
```

README 的 smoke 命令必须明确公网和本地都能跑：

```bash
BASE_URL=http://127.0.0.1:8789
curl "$BASE_URL/api/health"
curl "$BASE_URL/docs"
curl "$BASE_URL/api/demo"
```

如最终有公网 URL，把 `BASE_URL` 替换为公网地址并记录到 evidence。

## 7. 最终 QA checklist

QA 只认可命令输出、浏览器截图、API 响应、Git dry-run 和公开 URL，不认可“应该能跑”。

### 7.1 语法检查

```bash
.venv/bin/python -m py_compile server/*.py scripts/*.py
node --check web/app.js
git diff --check
```

通过标准：

- 无 Python 语法错误。
- 无 JS 语法错误。
- 无 trailing whitespace / conflict marker。

### 7.2 JSON / 配置检查

```bash
node -e "JSON.parse(require('fs').readFileSync('web/data/pointpoint_public_demo.json','utf8')); console.log('public payload ok')"
node -e "JSON.parse(require('fs').readFileSync('railway.json','utf8')); console.log('railway ok')"
python3 - <<'PY'
import tomllib
tomllib.load(open('fly.toml','rb'))
print('fly ok')
PY
```

如果私有 payload 存在，仅本地检查：

```bash
node -e "const d=JSON.parse(require('fs').readFileSync('web/data/pointpoint_demo.json','utf8')); console.log(d.books.length, d.graph.nodes.length, d.integration.decisions.length)"
```

不要把私有 payload 加入 Git。

### 7.3 API smoke

本地：

```bash
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789
```

另一个终端：

```bash
BASE_URL=http://127.0.0.1:8789
curl "$BASE_URL/api/health"
curl "$BASE_URL/docs"
curl "$BASE_URL/api/demo"
```

完整 API smoke：

1. `POST /api/projects` 创建项目。
2. `POST /api/projects/{project_id}/textbooks` 上传 Markdown 或 TXT。
3. `POST /api/projects/{project_id}/tasks/generate-graph` 启动任务。
4. `GET /api/tasks/{task_id}` 轮询到 `succeeded`。
5. `GET /api/projects/{project_id}/graph` 看到 `graph.nodes` 和 `integration.decisions`。
6. `POST /api/projects/{project_id}/rag/query` 返回 citations。
7. `POST /api/projects/{project_id}/feedback` 返回成功。
8. 对 public default demo 的写操作应拒绝。

### 7.4 浏览器 QA

用本地或公网 URL 验证：

- 首页能打开，不是空白页。
- 进入项目工作台后 G6 图谱非空。
- 左侧知识目录可展开 / 收起。
- 右侧 Documents / Review / Node detail 抽屉打开后不遮挡到不可用。
- 点击节点后详情有 source / citation。
- Review 面板能看到 merge / keep / remove 决策。
- RAG 输入问题后显示答案、citation、pipeline。
- 教师反馈按钮或表单能改变决策状态。
- 桌面宽度 `1365x900` 和 `2048x1280` 无横向溢出。
- 移动宽度 `390x844` 不出现文本严重重叠。

建议浏览器记录：

```text
docs/ops/evidence/pointpoint-final-public-home-2026-05-10.png
docs/ops/evidence/pointpoint-final-public-workspace-2026-05-10.png
docs/ops/evidence/pointpoint-final-public-rag-feedback-2026-05-10.png
```

截图路径只写入 evidence，不要推公开仓库。

### 7.5 公开仓库敏感文件检查

提交前必须跑：

```bash
git add -n . | rg '(textbooks/|data/textbook_|web/data/pointpoint_demo\.json|runtime/|uploads/|output/|\.pdf$|\.sqlite|\.sqlite3|\.db|\.env|docs/ops/evidence/.*\.(png|jpg|jpeg|webp))'
```

通过标准：

- 命令没有输出。
- 如果有输出，立刻停止提交，修 `.gitignore` 或取消暂存。

再检查将要提交的文件：

```bash
git add -n .
git status --short --ignored
```

禁止公开的内容：

- 教材 PDF、赛题 PDF、压缩教材 PDF。
- 完整 chunk JSONL、manifest、image inventory。
- `web/data/pointpoint_demo.json` 私有真实教材 payload。
- `runtime/`、`uploads/`、SQLite / DB。
- `.env`、API key、平台 token。
- 可能包含教材截图的 evidence 图片。

### 7.6 报告数据一致性检查

报告更新后，用私有 payload 对账：

```bash
node - <<'NODE'
const fs = require('fs');
const d = JSON.parse(fs.readFileSync('web/data/pointpoint_demo.json','utf8'));
const stats = {
  books: d.books?.length,
  nodes: d.graph?.nodes?.length,
  edges: d.graph?.edges?.length,
  decisions: d.integration?.decisions?.length,
  actions: (d.integration?.decisions || []).reduce((a,x)=>{a[x.action]=(a[x.action]||0)+1; return a;}, {}),
  atomic: d.atomic?.stats,
  integration: d.integration?.stats
};
console.log(JSON.stringify(stats, null, 2));
NODE
```

再人工核对 `report/整合报告.md`：

- 2 本书。
- 31 节点、17 边、31 决策。
- merge 20、keep 8、remove 3。
- 17,234 原子知识点。
- 6,364 图片 metadata。
- 30% 目标和当前压缩比一致。
- 3-5 个案例不是空泛模板。
- 有教师反馈案例。
- 有限制说明。

### 7.7 CDN 风险检查

当前前端依赖 CDN 加载 AntV G6、Lucide、Floating UI。最终 QA 要做二选一：

1. 接受网络依赖：在 evidence 里记录公网浏览器验证时 `window.G6`、Lucide icons、Floating UI 均可用。
2. 或者 vendor pinned bundles：把依赖放进本仓库静态目录并改为本地加载，再跑浏览器 QA。

如果时间不足，至少在 `docs/ops/risk-register.md` 保留风险：

```text
Public demo depends on CDN for graph/icons/popover; offline or blocked judging network may degrade UI.
```

## 8. 证据回填

Worker 4 不一定亲自跑所有 smoke，但最终交付前必须指导证据写到正确位置。

### 8.1 写入 `docs/ops/evidence-index.md`

新增 evidence 行建议覆盖：

- `report/整合报告.md` 已从模板改成当前两书案例报告，并完成 payload 数字对账。
- `docs/Agent 架构说明.md` 已补单 orchestrator 取舍、RAG pipeline、deterministic proof、teacher review、benchmark/smoke、创新点和局限。
- `docs/系统设计.md` 已补 API request/response 例子。
- `README.md` 已补公网 URL、运行方式、public/private payload 边界。
- 最终本地或公网 QA：语法、JSON、API、浏览器、敏感文件 dry-run。

证据格式：

```markdown
| 2026-05-10 | Final docs/report/QA guide and submission docs were aligned with private payload stats and public-safe boundaries. | Updated report/Agent/system/README guidance; verified payload stats and QA checklist. | Commands: `node ...`, `.venv/bin/python -m py_compile ...`, `node --check web/app.js`, `git add -n . ...`; URL: `<public-url>` | Pass | Remaining CDN/deployment/runtime persistence risks tracked in risk register. |
```

### 8.2 写入 `docs/ops/risk-register.md`

如果仍未完成，必须保留或新增这些风险：

- 公网 URL 未验证。
- public demo 太薄或还没替换成 rich synthetic payload。
- RAG 前言 / 版权页噪声排序未修。
- CDN 依赖未 vendor。
- Docker 未本地 build 验证。
- GitHub / 部署平台 credentials 仍需人工。
- FastAPI 公网缺少真实登录、限流、上传扫描和持久化增强。

风险不应隐藏。正确写法是：

```text
Status = Open
Mitigation = final smoke before submission / vendor CDN or record network requirement / keep public payload synthetic
Evidence = command output or absence of public URL evidence
```

### 8.3 写入 `docs/ops/handoff-ledger.jsonl`

完成 Docs/QA 文档后写一行 handoff，字段保持 JSONL：

```json
{"ts":"2026-05-10TXX:XX:XX+08:00","actor":"worker-4-docs-qa","summary":"Created second-half docs/report/QA engineering guide for final submission hardening.","changed_files":["docs/engineering/second-half/04-docs-report-qa-guide.md"],"verification":["manual content check against private payload stats"],"next":["Update report/整合报告.md","Update docs/Agent 架构说明.md","Update docs/系统设计.md","Update README.md","Run final QA and evidence backfill"]}
```

如果当前 Worker 被限制只写 `docs/engineering/second-half/04-docs-report-qa-guide.md`，则不要自己改 handoff；把这段交给 orchestrator 或最终 QA worker 执行。

## 9. Worker 4 交付定义

Worker 4 当前文件完成后，后续 Docs/QA 工程师应该能直接执行：

1. 按第 3 节改 `report/整合报告.md`。
2. 按第 4 节改 `docs/Agent 架构说明.md`。
3. 按第 5 节改 `docs/系统设计.md`。
4. 按第 6 节改 `README.md`。
5. 按第 7 节跑最终 QA。
6. 按第 8 节回填 evidence、risk、handoff。

不得做的事：

- 不要把私有真实教材 payload 改名后提交。
- 不要在报告里粘贴教材原文大段内容。
- 不要宣称 OCR/VLM 已完成，除非有真实接口 evidence。
- 不要把 public synthetic demo 写成真实教材结果。
- 不要为了文档分数伪造公网部署、LLM 调用或浏览器验证。
