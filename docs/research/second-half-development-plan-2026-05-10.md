# 下半场开发复盘与路线重排

Date: 2026-05-10

## 结论先行

PointPoint 现在已经不是“从零开始”的阶段，而是进入 **提交稳定化 + 评审得分补强** 阶段。

下半场不要继续大面积扩架构。最优路线是：

1. 先保证 GitHub public + 公网部署 + 公网 smoke，避免未完成提交。
2. 再把公开 demo 和上传项目两条路径都稳定到可展示图谱、整合决策、RAG、教师反馈。
3. 最后补强得分最高的文档/Agent 架构/工程规范/创新说明，而不是继续堆 VLM 或理想架构。

当前最大风险不是“功能完全没有”，而是：

- 公开部署还没有证据。
- 公开 synthetic demo 只有 2 个节点/2 条决策，太薄，不能代表主产品能力。
- 上传小样本能跑通任务/RAG/反馈，但会出现节点少、无足够整合或压缩不达标的情况。
- 新的 FTS5 + alias 检索能工作，但排序会把前言/版权页等噪声排在医学证据前面。
- `web/data/pointpoint_demo.json` 来自真实教材，不能推公开仓库；公开评审需要可安全展示但又足够有说服力的 payload。

## 重新理解赛题权重

PDF 赛题不是单一 RAG 题，而是多教材知识整合智能体题。评分结构决定了路线：

| 维度 | 分值 | 下半场意义 |
|---|---:|---|
| 文档完整性与可复现性 | 15 | 必须稳定，低成本高确定性。 |
| 功能完整度 | 25 | 需要端到端闭环，不要求每项都做深。 |
| 知识图谱可视化创新性 | 13 | 图谱主舞台必须可靠、有交互、有筛选/搜索或创新说明。 |
| Agent 架构设计 | 20 | 文档论证很值钱，不能只写模块名。 |
| 代码质量与工程规范 | 17 | 部署、目录、依赖、错误处理、隐私边界都能得分。 |
| 创新与自由发挥 | 10 | 只保留能解释清楚且能展示的创新。 |

关键判断：**文档 + 架构 + 工程规范合计 52 分**。如果部署和文档不稳，继续追求复杂模型收益很低。

## 当前进度核查

### 已有且可作为基线的能力

- FastAPI 服务：`server/main.py` 提供 `/api/*`、上传、任务、图谱、RAG、反馈、图片 asset、VLM analyze 接口。
- 本地持久化：SQLite + `runtime/artifacts/{project_id}/`。
- 输入解析：PDF/TXT/Markdown/DOCX 路径已接入，PDF 图片 metadata/部分原图 asset 可导出到私有 runtime。
- 图谱构建：`scripts/build_pointpoint_demo.py` 能用完整两本教材生成 31 个展示节点、31 条决策、17,234 个原子知识点、6,364 个图片 metadata 节点。
- RAG：`server/rag.py` + `server/retrieval.py` 已走 FTS5/BM25 + alias + RRF + fallback。
- 教师反馈：API 能写入 feedback 并更新项目 artifact 中的 decision 状态。
- 前端：项目首页、知识目录、G6 图谱、右侧 push drawer、RAG/反馈面板已实现。
- 文档：README、需求分析、系统设计、Agent 架构说明、整合报告、部署 runbook 已存在。
- 发布安全：`.gitignore` 已覆盖 PDF、完整 chunks、图片清单、runtime DB、generated output、private demo payload、retrieval index。

### 刚刚验证过的事实

- `python -m py_compile server/*.py scripts/*.py` 通过。
- `node --check web/app.js` 通过。
- public payload 与 private payload JSON 结构可解析。
- 完整两本教材 build 到临时 payload 成功：2 本书、31 节点、31 决策、17,234 原子知识点、6,364 图片 metadata，压缩目标达成。
- FastAPI 临时 runtime smoke 成功：health、public demo、创建项目、Markdown 上传、后台 graph task、RAG query、feedback update 全链路返回正常。
- Canonical content export 的 smoke 验证通过。
- FTS5/alias retrieval 可返回 5 条证据，但前 2 条被前言/版权页噪声占用，排序质量需要修。
- Git dry-run 没有显示 PDF、完整 chunks、private demo payload、runtime、evidence 图片等高风险文件会被加入。

## 覆盖矩阵

| 赛题要求 | 当前状态 | 下半场动作 |
|---|---|---|
| PDF/Markdown/TXT 必须支持 | 后端支持，smoke 验证了 Markdown；PDF 已有本地完整解析证据 | 用一个小 PDF 再跑 public-runtime smoke，记录证据。 |
| Word .docx 建议 | 后端有 DOCX XML text extraction | 保持为 P1/进阶，文档写清楚，不抢主线。 |
| 前端批量上传/状态 | 有上传区域和 API | 需要确认公网 UI 里上传后任务状态可见、错误可见。 |
| 单本 KG + 关系 >=3 类 | private payload 有节点/边和多种关系 | 公开 payload 太薄，需要做一个安全但更像真实能力的 public demo。 |
| 交互图谱 | G6 已接入 | 公网/浏览器二次验收，处理 CDN 风险。 |
| 频次可视化/多教材颜色 | payload 有 frequency/book colors | UI 上要确保看得见，文档截图/说明要指向它。 |
| 跨教材整合 + 30% | private payload 达标；上传小样本不达标 | 公开 demo 和默认演示必须用达标 payload；上传小样本显示 warning 是合理的。 |
| RAG chunk/top-5/citation | API 已有 top_k + citation，fallback 明确 | 修前言噪声，提高第一页效果。 |
| Teacher dialogue/feedback | API 和前端已有 action 反馈 | 公网 smoke 必须演示至少一条反馈改变 decision。 |
| `report/整合报告.md` | 存在，但偏模板化 | 下半场要从当前 artifact 回填真实统计和 3-5 个案例。 |
| docs/Agent 架构说明.md | 存在且方向正确 | 增加“创新点”“实验/benchmark 结果”“局限与取舍”。 |
| GitHub public + deployed URL | remote 已存在，未提交最新改动，未见公网 URL smoke | 这是最高优先级。 |

## 下半场优先级

### P0-A: 先保提交资格

目标：评审打开链接能看到完整作品，GitHub 不含敏感教材资产。

动作：

1. 最终 review `git add -n .`，确认只包含代码、文档、public-safe payload。
2. 提交当前改动，推到 `origin/main`。
3. 选择 Render/Railway/Fly 之一部署 Docker/FastAPI。
4. 公网 smoke：
   - `/api/health`
   - `/docs`
   - 首页
   - public demo graph
   - 创建项目
   - 上传 Markdown/TXT
   - graph task
   - RAG query
   - feedback update
5. 把公网 URL、GitHub URL、smoke 结果补进 evidence。

### P0-B: 让公开 demo 足够有说服力

目标：不能让 public demo 只有 2 个节点，看起来像玩具。

建议：

1. 不公开真实教材全文和 private `pointpoint_demo.json`。
2. 生成一个 **public synthetic rich demo**：
   - 5-8 个概念节点；
   - 8-12 条边；
   - 6-10 条 merge/keep/remove 决策；
   - 3 个教材来源；
   - 3 个 citation chunk，每条都是合成文本；
   - 压缩比 <= 30%；
   - 至少 1 条 high/medium teaching_risk 供教师反馈演示。
3. 把 `web/data/pointpoint_public_demo.json` 替换为 richer synthetic payload。
4. README 明确：public demo 是合成样例；真实教材通过上传或本地解析。

### P0-C: 修检索第一页质量

目标：RAG 第一屏不要把版权页/前言排在医学证据前面。

动作：

1. 在 `scripts/build_retrieval_index.py` 和 `server/retrieval.py` 加 front-matter/noise penalty。
2. 降低书名/出版社/前言 alias 的权重。
3. 对 query 命中主题词但文本像版权/前言的 chunk 降权。
4. 增加 smoke query：
   - 炎症的基本病理变化是什么？
   - 坏死和变性有什么区别？
   - 解剖结构如何帮助理解病变定位？
5. 验证 top-3 至少有 1-2 条正文医学证据，而不是前言。

### P0-D: 报告和文档回填真实数据

目标：拿文档/架构/工程规范分。

动作：

1. `report/整合报告.md` 从模板改成“当前两本书案例报告”：
   - 当前 2 本书统计；
   - 31 条决策摘要；
   - 3-5 个真实 decision 案例；
   - 30% 口径；
   - 教师反馈案例；
   - 限制说明。
2. `docs/Agent 架构说明.md` 增加：
   - RAG pipeline 的当前实现和检索质量改进；
   - 单 orchestrator 的取舍；
   - deterministic proof / teacher review 的创新点；
   - 已知局限；
   - smoke/benchmark 表格。
3. `docs/系统设计.md` 增加 API request/response 例子。
4. README 置顶公网部署、运行路径和 public/private payload 边界。

### P1: 有余力再做

只有 P0-A 到 P0-D 稳了再做：

- vendor AntV G6/Lucide/Floating UI，或准备 CDN 失败 fallback。
- 更完整的上传 PDF smoke。
- 轻量 benchmark 表格写入 Agent 架构说明。
- 导出报告为 PDF。
- 技术报告 P2 的材料收集。

## 建议时间切分

如果只剩约 2 小时：

1. 0-25 分钟：commit/push/deploy。
2. 25-45 分钟：公网 smoke 和证据记录。
3. 45-75 分钟：rich public synthetic demo + 前端检查。
4. 75-105 分钟：RAG noise penalty + 3 个 query smoke。
5. 105-120 分钟：报告/Agent 文档回填关键数据，最终提交。

如果只剩约 1 小时：

1. 0-20 分钟：commit/push/deploy。
2. 20-35 分钟：公网 smoke。
3. 35-50 分钟：public demo 变厚。
4. 50-60 分钟：Agent 文档加创新点与已知局限，最终提交。

## 暂停项

以下内容不要在提交前继续投入：

- 复杂 VLM/OCR 真实调用。
- 理想架构里的多数据库/工作流引擎。
- 多视图图谱大重构。
- 长篇 P2 技术报告。
- 真实医学正确性深度评审。

这些都可以写成未来方向，不应抢占提交稳定化。
