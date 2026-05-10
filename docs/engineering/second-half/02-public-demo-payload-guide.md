# 02. 公开安全 Demo Payload 工程指导文档

负责人：Worker 2
适用对象：Builder / Frontend 工程师
目标文件：`web/data/pointpoint_public_demo.json`

## 结论

下半场需要把 `web/data/pointpoint_public_demo.json` 从“能加载的玩具样例”升级成“可公开提交、可展示 PointPoint 核心能力的 rich synthetic demo”。不要直接公开 `web/data/pointpoint_demo.json`，也不要从真实教材 payload 复制 chunk、摘录、页码、图片或教材名。

当前 public demo 的主要问题：

- 只有 2 本合成书、2 个图谱节点、1 条边、2 条整合决策，无法体现多教材整合、关系网络、教师审阅和压缩决策能力。
- `integration.stats.graph_compression_ratio` 当前为 `0.4`，高于赛题要求的 `<= 0.3`，默认演示容易被评审认为压缩指标不达标。
- RAG 只有 2 个建议问题，citation chunks 只有 2 条，点击节点和提问时内容过薄。
- 没有明确的 teacher review case，无法稳定展示 feedback 后状态变化。

不能直接公开 private payload 的原因：

- `web/data/pointpoint_demo.json` 来自真实教材抽取，虽然是紧凑 payload，也仍包含教材标题、页码、短摘录、图谱决策和图片 metadata。
- 赛题允许参赛者本地使用材料，不等于允许把教材派生内容推到公开 GitHub 或公网静态 bundle。
- public demo 应证明产品能力，而不是伪装成真实教材抽取结果；公开样例必须明确标记为 `public_synthetic_demo`。

## 目标规格

新的 public synthetic payload 必须满足以下规格：

| 项目 | 目标 |
|---|---|
| 合成教材 | 3 本，全部为虚构标题，例如“合成教材 A：概念图谱导论” |
| graph.nodes | 5-8 个 integrated 节点 |
| graph.edges | 8-12 条边 |
| integration.decisions | 6-10 条，覆盖 `merge` / `keep` / `remove` |
| chunks | 至少 6 条合成 citation chunks，每本至少 2 条 |
| atomic.knowledgePoints | 12-24 条合成原子知识点 |
| atomic.imageFigures | 1-3 个 metadata-only 合成图片节点，`byteSize` 必须为 0 |
| compression | `graph_compression_ratio <= 0.3`，`content_compression_ratio <= 0.3`，`target_met: true` |
| RAG | 4-6 个 suggested questions，必须能覆盖图谱、压缩、教师反馈和引用 |
| teacher review | 至少 1 条 `status: "needs_review"` 或 `status: "pending_review"` 的决策，并带 `teaching_risk` 或可解释风险字段 |

建议的合成主题不要使用真实医学教材原文。可以使用“课程设计 / 概念图谱 / 证据引用 / 教师审阅 / 压缩策略”这类产品自举主题，既安全，又能展示 PointPoint 自身能力。

## 合成内容边界

必须遵守：

- 不复制真实教材原文、章节标题、页码片段、图注、表格、习题或目录。
- 不包含 PDF bytes、图片 bytes、base64、真实图片 URL、真实教材扫描图。
- 不把 `textbooks/`、`data/textbook_chunks*.jsonl`、`data/textbook_images*.jsonl` 的内容搬进 public payload。
- 不把 synthetic chunk 写成“摘自某真实教材第 X 页”；必须使用虚构教材标题和合成页码。
- 不伪装成真实抽取结果。`inputScope.mode` 必须是 `public_synthetic_demo`，`testCase.purpose` 必须说明这是公开合成样例。
- 图片节点只能是 metadata-only：`format: "synthetic"`、`byteSize: 0`、`publicPayload: "metadata_only"`。

可以做：

- 用 private payload 的字段结构、决策字段和压缩统计口径作为 schema 参考。
- 合成短 citation chunk，每条 80-180 字，写成“教材式说明”，但内容必须原创。
- 合成 3 本教材之间的重复、互补和噪声关系，用来展示 `merge`、`keep`、`remove`。

## 推荐 JSON 结构

保持现有顶层区块，避免前端适配成本：

```json
{
  "generated_at": "2026-05-10T00:00:00+00:00",
  "product": {},
  "inputScope": {},
  "testCase": {},
  "granularity": {},
  "compression_method": "",
  "compressionPolicy": {},
  "compression_policy": {},
  "books": [],
  "chunks": [],
  "graph": {},
  "atomic": {},
  "integration": {},
  "rag": {},
  "report": {}
}
```

字段映射要求：

| 区块 | 用途 | 必填要点 |
|---|---|---|
| `product` | 产品定位 | `name: "PointPoint"`、`domainAgnostic: true`、`currentTestCaseOnly: false` |
| `inputScope` | 公开样例边界 | `mode: "public_synthetic_demo"`、`includeBooks: []`、`sourceDirectory: "runtime/uploads/"` |
| `testCase` | 合成案例说明 | `name` 写“公开合成演示”，`purpose` 说明不含教材原文/PDF/图片 bytes，`books` 对齐 3 本合成书 |
| `granularity` | 原子层口径 | 保留 `defaultGraphLayer`、`atomicGraphLayer`、`knowledgePointRule`、`imageRule`、`publicCopyrightBoundary` |
| `books` | 左侧目录和颜色图例 | 3 条，包含 `id`、`title`、`rawTitle`、`pages`、`chunks`、`color` |
| `chunks` | RAG/citation 证据 | 6 条以上，包含 `id`、`book`、`bookTitle`、`page`、`chapter`、`excerpt`、`keywords` |
| `graph.nodes` | G6 节点 | 5-8 条，包含 `id`、`label`、`type`、`bookIds`、`bookTitles`、`pages`、`frequency`、`importance`、`excerpt`、`sourceChunkIds`、`status` |
| `graph.edges` | G6 边 | 8-12 条，包含 `id`、`source`、`target`、`type`、`weight`、`reason`，`source/target` 必须指向已存在 node id |
| `graph.layers` | 前端统计 | `integrated.nodes/edges` 与实际数组长度一致；`atomic` 与 `atomic.stats` 一致 |
| `atomic` | 原子证据层 | `stats`、`knowledgePoints`、`imageFigures`、`edges`；原子边必须指向存在的 kp/fig/node |
| `integration.stats` | 压缩显示 | `original_nodes` 要足够大，让 `integrated_nodes / original_nodes <= 0.3`；同时写 `target_met: true` |
| `integration.decisions` | 决策面板 | 6-10 条，覆盖 merge/keep/remove；每条有 `id`、`type`、`resultNodeId`、`affectedNodeIds`、`reason`、`confidence`、`status` |
| `rag` | 建议问题 | 4-6 条 `suggestedQuestions`，用来引导评审点击 |
| `report` | 报告预览 | `summary`、`bullets`，建议增加 `cases` 和 `teaching_integrity`，与决策和压缩统计一致 |

`compressionPolicy` 和 `compression_policy` 建议同时保留，内容相同，兼容当前 private payload 的双字段写法。

## 合成教材建议

建议使用 3 本虚构教材：

1. `book-syn-a`：`合成教材 A：概念图谱导论`
2. `book-syn-b`：`合成教材 B：课程整合工作流`
3. `book-syn-c`：`合成教材 C：证据引用与教师审阅`

建议节点：

- `concept-knowledge-graph`：知识图谱
- `concept-atomic-point`：原子知识点
- `concept-citation-rag`：引用问答
- `concept-compression-policy`：压缩策略
- `concept-teacher-review`：教师审阅
- `concept-noise-filtering`：噪声过滤
- `concept-report-output`：整合报告

建议关系：

- `atomic_point -> knowledge_graph`：`builds`
- `citation_rag -> atomic_point`：`retrieves`
- `compression_policy -> knowledge_graph`：`compresses`
- `teacher_review -> compression_policy`：`revises`
- `teacher_review -> report_output`：`updates`
- `noise_filtering -> citation_rag`：`improves`
- `noise_filtering -> compression_policy`：`protects`
- `report_output -> knowledge_graph`：`summarizes`
- `citation_rag -> teacher_review`：`grounds`

建议决策分布：

- 3-4 条 `merge`：合并跨书同义概念，例如“知识图谱 / 概念网络 / 教学图谱”。
- 2-3 条 `keep`：保留互补概念，例如“教师审阅”和“引用问答”不能合并。
- 1-2 条 `remove`：移除目录、封面说明、重复样例等合成噪声。
- 1 条 teacher review case：把某条 `merge` 标为 `needs_review`，理由是“合并可能掩盖教学流程与证据检索的差异，需要教师确认”。

## 关键字段示例

决策示例：

```json
{
  "id": "decision-review-merge-risk",
  "type": "merge",
  "resultNodeId": "concept-compression-policy",
  "affectedNodeIds": ["kp-b-03", "kp-c-04"],
  "sourceBookIds": ["book-syn-b", "book-syn-c"],
  "reason": "两条原子知识点都描述压缩阈值，但一本强调自动压缩，另一本强调教师复核，因此先合并到压缩策略节点并标记复核。",
  "confidence": 0.71,
  "status": "needs_review",
  "teaching_risk": {
    "level": "medium",
    "reasons": ["合并后可能弱化教师确认步骤"],
    "recommended_action": "教师确认后选择接受合并或拆分为两个节点"
  },
  "compression_effect": {
    "before_nodes": 2,
    "after_nodes": 1
  },
  "feedbackHistory": []
}
```

图片 metadata 示例：

```json
{
  "id": "fig-syn-a-01",
  "label": "合成教材 A p.3 image 1",
  "bookTitle": "合成教材 A：概念图谱导论",
  "page": 3,
  "imageIndex": 1,
  "width": 1200,
  "height": 800,
  "format": "synthetic",
  "byteSize": 0,
  "publicPayload": "metadata_only"
}
```

压缩统计示例：

```json
{
  "original_nodes": 24,
  "integrated_nodes": 7,
  "graph_compression_ratio": 0.2917,
  "content_compression_ratio": 0.18,
  "target_ratio": 0.3,
  "target_met": true,
  "warnings": []
}
```

## 前端验证点

替换 public payload 后，Frontend 工程师必须验证：

1. G6 渲染：默认首页进入公开 demo 后，画布出现 5-8 个节点和 8-12 条边，不是空白 canvas。
2. 节点点击：点击任一节点后，右侧详情能看到 label、summary/excerpt、来源教材、页码、source chunk。
3. RAG 建议问题：RAG 面板展示 4-6 个 suggested questions；点击或复制问题后，返回内容能显示 synthetic citation。
4. Feedback 状态变化：选择 teacher review case，提交反馈后，决策状态从 `needs_review` / `pending_review` 变成前端可见的新状态，图谱或决策面板同步更新。
5. 压缩比显示：页面能显示 `graph_compression_ratio <= 0.3` 和 `content_compression_ratio <= 0.3`，且不出现 warning。
6. 颜色图例：3 本合成教材在目录/图例/节点来源中能区分。
7. 原子层统计：能看到 knowledge points、image figures、atomic edges 的数量，且图片显示为 metadata-only。
8. 控制台：浏览器 console 不应出现 JSON parse、missing node、G6 render、feedback API 相关错误。

## 生成与替换流程

### 1. 备份现有 public payload

```bash
cp web/data/pointpoint_public_demo.json \
  web/data/pointpoint_public_demo.json.bak-$(date +%Y%m%d-%H%M%S)
```

备份文件只用于本地回滚。若 `.gitignore` 没有覆盖 `*.bak-*`，提交前不要把备份加进 Git。

### 2. 编辑 public payload

只编辑：

```text
web/data/pointpoint_public_demo.json
```

不要编辑或复制：

```text
web/data/pointpoint_demo.json
data/textbook_chunks*.jsonl
data/textbook_images*.jsonl
textbooks/*.pdf
runtime/
```

### 3. JSON 结构校验

运行结构和指标断言：

```bash
node - <<'NODE'
const fs = require('fs');
const file = 'web/data/pointpoint_public_demo.json';
const data = JSON.parse(fs.readFileSync(file, 'utf8'));

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

const nodeIds = new Set(data.graph.nodes.map((node) => node.id));
const kpIds = new Set((data.atomic.knowledgePoints || []).map((kp) => kp.id));
const figIds = new Set((data.atomic.imageFigures || []).map((fig) => fig.id));
const atomicIds = new Set([...kpIds, ...figIds, ...nodeIds]);

assert(data.inputScope.mode === 'public_synthetic_demo', 'inputScope.mode must be public_synthetic_demo');
assert(data.product.name === 'PointPoint', 'product.name must be PointPoint');
assert(data.product.domainAgnostic === true, 'domainAgnostic must be true');
assert(data.product.currentTestCaseOnly === false, 'public demo cannot be currentTestCaseOnly');
assert(data.books.length === 3, 'public demo must have exactly 3 synthetic books');
assert(data.chunks.length >= 6, 'public demo needs at least 6 synthetic chunks');
assert(data.graph.nodes.length >= 5 && data.graph.nodes.length <= 8, 'graph.nodes must be 5-8');
assert(data.graph.edges.length >= 8 && data.graph.edges.length <= 12, 'graph.edges must be 8-12');
assert(data.integration.decisions.length >= 6 && data.integration.decisions.length <= 10, 'decisions must be 6-10');
assert(data.integration.stats.graph_compression_ratio <= 0.3, 'graph compression must be <= 0.3');
assert(data.integration.stats.content_compression_ratio <= 0.3, 'content compression must be <= 0.3');
assert(data.integration.stats.target_met === true, 'target_met must be true');
assert((data.rag.suggestedQuestions || []).length >= 4, 'need at least 4 suggested RAG questions');
assert(data.integration.decisions.some((d) => ['needs_review', 'pending_review'].includes(d.status)), 'need one teacher review case');

for (const edge of data.graph.edges) {
  assert(nodeIds.has(edge.source), `graph edge source missing: ${edge.id}`);
  assert(nodeIds.has(edge.target), `graph edge target missing: ${edge.id}`);
}
for (const edge of data.atomic.edges || []) {
  assert(atomicIds.has(edge.source), `atomic edge source missing: ${edge.source}`);
  assert(atomicIds.has(edge.target), `atomic edge target missing: ${edge.target}`);
}
for (const fig of data.atomic.imageFigures || []) {
  assert(fig.publicPayload === 'metadata_only', `figure must be metadata_only: ${fig.id}`);
  assert(Number(fig.byteSize || 0) === 0, `public figure byteSize must be 0: ${fig.id}`);
}

const serialized = JSON.stringify(data);
assert(!serialized.includes('局部解剖学'), 'must not include private textbook title 局部解剖学');
assert(!serialized.includes('病理学'), 'must not include private textbook title 病理学');
assert(!serialized.includes('data:image/'), 'must not include image data URL');
assert(!serialized.includes('base64,'), 'must not include base64 payload');

console.log('public payload ok', {
  books: data.books.length,
  chunks: data.chunks.length,
  nodes: data.graph.nodes.length,
  edges: data.graph.edges.length,
  decisions: data.integration.decisions.length,
  graphRatio: data.integration.stats.graph_compression_ratio,
  contentRatio: data.integration.stats.content_compression_ratio
});
NODE
```

### 4. 前端语法校验

即使只改 JSON，也要确认前端脚本仍可解析：

```bash
node --check web/app.js
```

如本轮修改了构建脚本或服务端，再补充：

```bash
python3 -m py_compile server/*.py scripts/*.py
```

### 5. HTTP 预览

启动 FastAPI，显式指定 public payload：

```bash
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789
```

另开终端检查：

```bash
curl -s http://127.0.0.1:8789/api/health
curl -s http://127.0.0.1:8789/api/public-demo | node -e "let s='';process.stdin.on('data',d=>s+=d);process.stdin.on('end',()=>{const d=JSON.parse(s); console.log(d.graph.nodes.length, d.graph.edges.length, d.integration.decisions.length)})"
curl -I http://127.0.0.1:8789/
curl -I http://127.0.0.1:8789/docs
```

预期：

- `/api/health` 返回 ok/healthy。
- `/api/public-demo` 返回 5-8 节点、8-12 边、6-10 决策。
- `/` 和 `/docs` 返回 200。

### 6. 浏览器 smoke

打开：

```text
http://127.0.0.1:8789
```

人工操作顺序：

1. 进入公开 demo 项目。
2. 确认 G6 画布非空，节点数量明显多于旧版 2 节点。
3. 点击 `知识图谱` / `教师审阅` / `引用问答` 等节点，查看右侧详情。
4. 打开 RAG 面板，确认建议问题出现，并用一条问题返回 citation。
5. 打开整合决策，找到 `needs_review` case，提交一条教师反馈。
6. 确认状态变化可见，且刷新后 public demo 没有被写坏；公开 demo 写接口如被拒绝是合理行为，真实 feedback smoke 应在新建项目中验证。
7. 检查压缩指标显示 `<=30%`。
8. 打开 DevTools Console，确认无红色错误。

## 完成定义

该任务完成必须同时满足：

- `web/data/pointpoint_public_demo.json` 是 public-safe synthetic payload。
- 有 3 本合成教材、5-8 节点、8-12 边、6-10 决策。
- 至少包含 1 个 teacher review case。
- `graph_compression_ratio <= 0.3`、`content_compression_ratio <= 0.3`、`target_met: true`。
- 没有真实教材标题、真实教材摘录、PDF bytes、图片 bytes、base64、private runtime 路径。
- `node --check web/app.js` 通过。
- HTTP preview 能返回 `/api/health`、`/api/public-demo`、`/`、`/docs`。
- 浏览器 smoke 覆盖 G6 渲染、节点点击、RAG 建议问题、feedback 状态变化、压缩比显示。

## 证据记录

完成后在 `docs/ops/evidence-index.md` 追加一条证据，建议记录：

- 日期：`2026-05-10`
- Claim：`PointPoint public synthetic demo payload has been upgraded to a public-safe rich sample.`
- Evidence：
  - JSON assertion 输出：books/chunks/nodes/edges/decisions/compression ratios。
  - `node --check web/app.js` 输出。
  - HTTP preview 的 `/api/health`、`/api/public-demo`、`/`、`/docs` 结果。
  - 浏览器 smoke 截图路径。
  - Git dry-run 确认未包含 private payload、PDF、chunks、image inventories、runtime。
- Status：`Pass`
- Residual risk：如仍依赖 G6 CDN、public demo 是合成样例而非真实教材抽取，应如实写明。

如果实际替换 payload 时发现字段变更导致前端无法显示，不要临时删字段绕过；先保持上述区块名不变，再让 Frontend 工程师按现有读取逻辑补兼容。
