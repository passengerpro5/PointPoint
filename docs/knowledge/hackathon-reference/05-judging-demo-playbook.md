# 05. Judging And Demo Playbook

## Judging Criteria Seen Across Similar Events

| Criterion | Meaning For Atlas | Sources |
|---|---|---|
| Runnable product | Public URL or local app must open and respond; no placeholder links. | Devpost criteria, Pulse Foundry rules |
| Real workflow | Demo must show usable interaction, not slide-only concept. | Google Solution Challenge, Pulse Foundry |
| Clear problem/user | Target user and use case must be obvious. | Stanford health++, Google Solution Challenge |
| Technical implementation | Show ingestion, retrieval, grounding, audit, and UI flow. | GSA Federal AI Hackathon, Pulse Foundry |
| AI quality | Evidence quality, grounding, guardrails, and output relevance matter more than model name. | GSA, Pulse Foundry, RAG eval practice |
| Impact/feasibility | Works in contest constraints and can scale after contest. | HealthHacks, Devpost judging help |
| Short demo compression | 2-4 minute demo must show task completion, not architecture lecture. | MIT Hacking Medicine handbook, Google demo rules |
| Evidence loop | Metrics, code clarity, and traceable evidence help judges trust output. | Kaggle-style challenge norms |

## Anti-Patterns

- Slide-only submission or inaccessible app.
- Generic AI doctor / AI tutor / health assistant without a specific workflow.
- Plain quiz/self-test with no mechanism chain or evidence audit.
- Long answer with no citations, page numbers, confidence, or conflict flags.
- Landing page first screen that hides the actual tool.
- Overclaiming diagnosis, prescription, or patient-facing medical advice.

## First Screen Recommendation

**Do not build a marketing hero. Build the tool as the first screen.**

Layout:

- Left: input and sample buttons:
  - `炎症为什么会导致发热？`
  - `这段学生答案有哪些错误？`
  - `休克和缺氧的机制链怎么串？`
- Center: mechanism chain and cross-textbook map.
- Right: audit panel:
  - citation coverage
  - unsupported claims
  - concept gaps
  - textbook-in/textbook-out status
  - safety boundary

Primary button:

`生成机制链与证据审计`

## 4-Minute Demo Flow

| Time | Action | What Judge Sees |
|---:|---|---|
| 0:00-0:20 | One-sentence problem | Students do not lack answers; they lack cross-textbook mechanism reasoning and traceable evidence. |
| 0:20-1:20 | Query: `炎症为什么会导致发热？` | Mechanism chain with page citations. |
| 1:20-2:20 | Paste a flawed student answer | Claims are marked wrong / unsupported / missing evidence, then repaired. |
| 2:20-3:10 | Show concept map | Same concept connects pathology, pathophysiology, microbiology, physiology, etc. |
| 3:10-3:50 | Show reliability panel | Citation coverage, refusal boundary, no patient data, no diagnosis. |
| 3:50-4:00 | Close | From memorizing answers to evidence-traceable mechanism reasoning. |

## Demo Script

```text
医学教材很多，学生不是缺答案，而是缺一个能把七本书串起来、
解释机制、指出答案漏洞、并回到教材出处的工具。

如果正式命题匹配教材推理和证据审计方向，MedReason Atlas 可以作为医学教材可信推理与答案审计工作台。
它不会替代医生，也不做诊断处方。它只基于指定教材做学习解释、
机制链构建、概念地图和答案审计。
```
