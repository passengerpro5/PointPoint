# Hackathon Reference Knowledge Base

Date: 2026-05-10
Scope: AI x 大健康极速黑客松赛前知识库。`MedReason Atlas` 是候选参考壳，不是命题公布前已经决定的作品。

## Core Judgment

公开案例、竞品、技术架构、评审标准和医学教育研究共同指向同一个结论：

如果正式命题落在医学教材理解、引用、推理或审计上，最值得复用的不是普通医学问答或自测题库，而是“医学教材可信推理与答案审计工作台”这一类组件组合。

MedReason Atlas 候选壳包含：

- Source-first：先选定 7 本教材/章节，再回答。
- Evidence-grounded：每个关键结论回链到教材页码和原文片段。
- Mechanism-first：把“正常结构/功能 -> 病理改变 -> 病理生理机制 -> 表现”串起来。
- Cross-book：同一个概念跨解剖、组胚、生理、微生物、病理、传染病、病生关联。
- Claim audit：把学生答案或 AI 答案拆成 claim，标注支持、证据不足、冲突、推理跳步。
- Figure/page navigation：先做轻量图表页码定位，不急着上完整 VLM。
- Safety boundary：医学学习和教材证据核查，不做诊断、处方或真实患者决策。

## Files

- `01-winning-hackathon-cases.md`: 近一年类似黑客松、挑战赛和优秀作品案例。
- `02-products-and-market.md`: 市面和线上同类产品、竞品、邻域学习/研究工具。
- `03-technical-architecture.md`: PDF RAG、GraphRAG、agentic RAG、claim audit、文档解析等技术架构。
- `04-medical-education-reasoning.md`: 医学教育、概念图谱、机制推理、虚拟病例等参考案例。
- `05-judging-demo-playbook.md`: 评审标准、demo flow、第一屏建议。
- `06-evaluation-safety.md`: 评测基准、幻觉审计、安全指标。
- `07-implementation-stack.md`: 5 小时现场可落地技术栈。
- `08-review-notes-and-gaps.md`: 审查结论、覆盖边界、后续补漏方向。
- `source-registry.jsonl`: 结构化索引，供脚本和后续 agent 检索。

## How To Search

```bash
python3 scripts/search_hackathon_reference.py claim audit
python3 scripts/search_hackathon_reference.py --tag core --limit 20
python3 scripts/search_hackathon_reference.py --category implementation_stack FTS5
python3 scripts/search_hackathon_reference.py --show-url "医学教学智能体"
```

## Reliability Policy

- `reliability=high`: 官方、主办方、大学、医院、政府、论文/官方文档。
- `reliability=medium`: 行业媒体、项目方新闻、技术伙伴页面。
- `reliability=low`: 二手转载、社区页面、无法完整核验的榜单。
- `adoption=core`: 如果官方命题匹配教材推理/审计方向，对候选壳可直接借鉴。
- `adoption=reference`: 有参考价值，但不能替代正式命题路由。
- `adoption=avoid`: 诊疗风险高、实现过重、或容易做成普通套壳。

## Pre-Prompt Candidate

如果正式命题匹配 MedReason Atlas 候选壳，demo 第一屏应是“医学推理审计台”，而不是宣传首页：

1. 左侧输入：示例问题和学生答案粘贴区。
2. 中间输出：机制链、跨教材连接、教材引用。
3. 右侧审计：引用覆盖、潜在幻觉、概念遗漏、安全边界。

4 分钟演示顺序：

1. 解释痛点：学生不缺答案，缺跨教材机制解释和可追溯证据。
2. 跑“炎症为什么会导致发热？”展示机制链和页码引用。
3. 粘贴错误学生答案，展示 claim audit。
4. 展示跨教材概念图。
5. 展示引用覆盖、拒答边界和无真实患者数据。
