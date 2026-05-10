# 下半场工程指导总入口

Date: 2026-05-10

这组文档把 `docs/research/second-half-development-plan-2026-05-10.md` 拆成可执行工程手册。执行顺序只有一个原则：**先保提交和公网可用，再补强公开 demo 与 RAG 首屏质量，最后回填高分文档和 QA 证据。**

## 执行顺序

### 1. 提交与部署

先读：[01-submission-deploy-runbook.md](01-submission-deploy-runbook.md)

目标：

- 确认 GitHub staged files 不包含教材、PDF、完整 chunks、图片清单、runtime DB、private demo 或 secrets。
- commit/push 到正确 remote。
- 部署 FastAPI 服务到 Render/Railway/Fly。
- 对公网 URL 跑 `/api/health`、`/docs`、首页、public demo graph、项目创建、上传、任务、RAG、feedback smoke。

完成门槛：

- 有 GitHub public URL。
- 有公网应用 URL。
- smoke 结果写回 `docs/ops/evidence-index.md`。

### 2. 公开安全 Demo

再读：[02-public-demo-payload-guide.md](02-public-demo-payload-guide.md)

目标：

- 把 `web/data/pointpoint_public_demo.json` 从 2 节点玩具样例升级成 rich synthetic demo。
- 保持 public demo 绝对不含真实教材原文、PDF、图片 bytes、完整 chunk、真实教材派生摘录。
- 稳定展示 graph、merge/keep/remove、30% 压缩、RAG citation、teacher feedback。

完成门槛：

- public payload 有 3 本合成教材、5-8 个节点、8-12 条边、6-10 条决策。
- `graph_compression_ratio <= 0.3` 且 `target_met=true`。
- 浏览器 smoke 证明 G6、节点详情、RAG、feedback 可用。

### 3. RAG 检索质量

再读：[03-rag-retrieval-quality-guide.md](03-rag-retrieval-quality-guide.md)

目标：

- 复核并固化核心医学 query 不再被前言、版权页、目录页抢排；如果回归失败，再按指南修复。
- 在现有 FTS5/BM25 + alias + RRF 架构上复核 front-matter/noise penalty 和回归夹具。
- 保持 citation、fallback、project-local index、public demo 都能工作。

完成门槛：

- “炎症”“坏死/变性”“解剖定位”等 smoke query 的 top-3 至少包含正文证据。
- pipeline metadata 能说明 retriever、penalty、fallback 状态。
- 失败或边界情况写入 risk。

### 4. 报告、Agent 文档与最终 QA

最后读：[04-docs-report-qa-guide.md](04-docs-report-qa-guide.md)

目标：

- 把 `report/整合报告.md` 从模板改成当前两书案例报告。
- 把 `docs/Agent 架构说明.md` 补成可拿分的架构论证文档。
- 在 `docs/系统设计.md` 增加 API 请求/响应例子。
- 在 README 突出公网运行、public/private payload 边界和敏感文件禁入规则。
- 跑最终 QA 并回填 evidence、risk、handoff。

完成门槛：

- 报告数字和 payload 对账。
- Agent 文档包含单 orchestrator 取舍、RAG pipeline、deterministic decision proof、teacher review、benchmark/smoke、创新点和局限。
- 最终 QA 覆盖语法、JSON、API、浏览器、敏感文件、报告数据一致性、CDN 风险。

## 最短路径

如果时间只够做一轮，按这个压缩版执行：

1. 跑 `01` 的 Git preflight，提交并部署。
2. 跑公网 smoke，先把 URL 交上去。
3. 按 `02` 加厚 public demo，避免默认页面像玩具。
4. 按 `04` 只补 Agent 文档创新点、局限和报告真实统计。
5. 如果还有 20 分钟，再按 `03` 补 RAG regression fixtures，防止 front-matter 噪声回归。

## 禁止事项

- 不要把 `web/data/pointpoint_demo.json` 推到公开仓库。
- 不要把真实教材 PDF、赛题 PDF、完整 chunks、图片清单、runtime DB 或 evidence 截图推到公开仓库。
- 不要在部署未稳定前继续扩 VLM/OCR、理想架构、多数据库或 P2 技术报告。
- 不要把 public synthetic demo 说成真实教材抽取结果。

## 交接口径

完成任一阶段后，必须把三件事写清楚：

- Evidence：命令、URL、结果、截图或 smoke 输出。
- Risk：仍未解决的问题和可接受降级。
- Handoff：下一位工程师要做什么、不要碰什么、哪些文件是事实源。
