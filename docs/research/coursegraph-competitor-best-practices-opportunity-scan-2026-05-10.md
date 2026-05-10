# PointPoint 竞品、最佳实践与机会空白调研

Date: 2026-05-10
Scope: 基于正式赛题“学科知识整合智能体”的竞品扫描、行业最佳实践和窄领域机会分析。

## 结论先行

当前最值得参考的不是单个医学 AI 产品，而是四类产品能力的组合：

1. NotebookLM / Elicit / Consensus 这类 source-first 证据工作台。
2. CortexOS / Knodegraph / GraphRAG 这类文档到知识图谱的可视化与检索架构。
3. Osmosis AI / AMBOSS AI Mode / Lecturio AI Tutor / ScholarRx TAI 这类医学教育 AI 学习闭环。
4. ClinicalKey AI / RAGAS / LlamaIndex CitationQueryEngine 这类证据引用、引用校验和 faithfulness 评估范式。

但正式赛题需要的核心形态，公开市场上没有看到成熟完整版本：

> 多教材输入 -> 单书知识图谱 -> 跨书语义对齐 -> merge / keep / remove 决策账本 -> <=30% 教学压缩 -> 教师反馈修改 -> 图谱和报告同步更新。

所以 PointPoint 的赢面不在“会回答问题”，而在“把教材整合过程做成可审阅、可解释、可撤销、可交付的教师工作台”。

## 赛题约束对竞品研究的影响

正式赛题要求的是通用学科教材整合智能体，7 本基础医学教材只是验证样例。竞品研究因此按能力拆解，而不是只看医疗问答：

- 输入：PDF / Markdown / TXT / DOCX / Excel 等教材材料。
- 结构化：章节、chunk、知识点、关系、出处。
- 图谱：单书图谱、多书颜色区分、节点详情回源。
- 整合：跨书对齐、去重、提纯、压缩到 <=30%。
- 决策：每次合并/删除/保留都有理由、置信度、影响节点和引用。
- 人机协同：教师能追问为什么，并修改至少一条整合决策。
- 输出：RAG 问答、整合报告、Agent 架构说明和开发文档。

## 竞品地图

### A. Source-first 知识工作台

| 产品 | 可借鉴点 | 对 PointPoint 的启发 | 局限 |
|---|---|---|---|
| [NotebookLM](https://support.google.com/notebooklm/answer/16215270?co=GENIE.Platform%3DDesktop&hl=en) | 上传/选择来源、按来源回答、自动摘要、Mind Map、学习材料生成 | 左侧“教材源面板”必须成为核心，而不是隐藏配置；每个回答和节点都要可追溯到教材 | 更偏 source-grounded notebook，不做跨教材合并/删除决策账本 |
| [Elicit](https://elicit.com/solutions/literature-review) | 协议 -> 检索 -> 筛选 -> 数据抽取 -> 综合报告；每个筛选/抽取都有理由和引用 | 把“教材整合”做成 systematic review 式流程：候选节点、是否合并、排除理由、支持原文 | 面向论文综述，不面向教材图谱和教学压缩 |
| [Consensus](https://help.consensus.app/en/articles/9922673-how-consensus-works) | 混合检索：semantic search + BM25；先检索再生成；用质量信号重排 | PointPoint 检索层应先用 BM25 + embedding + rerank/RRF，而不是纯向量或纯关键词 | 处理论文，不处理多本教材间结构差异 |
| [Scite](https://scite.ai/) | supporting / contrasting / mentioning 的证据标签 | 可迁移为 textbook-supported / conflicted / not-found / broader-than-source | 教材没有 citation network，需要自己构造跨书证据关系 |
| [SciSpace](https://typeset.io/) | PDF 高亮、段落级问答、论文阅读助手 | 节点详情需要展示原文片段和页码，支持“从图谱跳回教材” | 重点是单篇论文阅读，不是多书压缩 |
| [Perplexity Spaces](https://www.perplexity.ai/help-center/) | 文件/网络来源组合、引用式回答 | 可以借鉴“项目空间”概念，把 7 本教材作为一个固定 workspace | 缺少教师可编辑整合决策 |

### B. 文档转知识图谱 / 可视化理解工具

| 产品/项目 | 可借鉴点 | 对 PointPoint 的启发 | 局限 |
|---|---|---|---|
| [CortexOS](https://www.swiftintellect.com/cortexos) | PDF 教材 -> 知识图谱、概念卡、练习题、学习路径、材料内 AI tutor | 证明“PDF 变可视化学习图谱”是有明确产品吸引力的；中间主舞台应是图谱 | 更偏单 PDF 学习系统，不做多教材合并/压缩/教师审稿 |
| [Knodegraph](https://knodegraph.com/) | PDF/DOCX/TXT/MD -> 实体关系抽取；staged review；可拖拽编辑、撤销、导出 | staged review 和 undo/redo 非常适合 merge/keep/remove 决策；导出 JSON/CSV 可借鉴 | 通用知识图谱，不带教学完整性、压缩比和教材引用深逻辑 |
| [Microsoft GraphRAG](https://microsoft.github.io/graphrag/query/overview/) | local search 结合 KG 和原文 chunk；global search 用社区报告理解全集 | PointPoint 可以把“单节点问答”和“整本教材体系总结”分成 local/global 两种模式 | 完整 GraphRAG 构建偏重，5 小时不能照搬 |
| [LightRAG](https://github.com/HKUDS/LightRAG) | 图谱/文本双检索，近年加入 citation、rerank、RAGAS 集成 | 借鉴“轻量图谱 + 文本证据”组合，先做 20-80 个高价值节点 | 不要现场安装完整栈，借结构即可 |
| [RAGFlow](https://github.com/infiniflow/ragflow) | PDF RAG、chunk trace、证据卡、企业级文档问答 | 借证据卡 UX：点击回答句子能看到教材 chunk/page | Docker/服务复杂度过高，不适合 5 小时主路径 |
| [LlamaIndex CitationQueryEngine](https://developers.llamaindex.ai/python/examples/query_engine/citation_query_engine/) | citation_chunk_size、source_nodes、逐条引用检查 | RAG 回答要保留 source nodes，并能检查引用粒度 | 框架可选；实现层可手写轻量版 |

### C. 医学教育 AI 与学习闭环

| 产品/案例 | 可借鉴点 | 对 PointPoint 的启发 | 局限 |
|---|---|---|---|
| [Osmosis AI](https://www.osmosis.org/features/osmosis-ai) | Elsevier 内容支撑；问答后生成 flashcard、quiz、summary；内容与视频/主题联动 | RAG 后不要停在答案，应该能生成“精华节点卡/复习问题/教学摘要” | 主要是医疗学习平台内 tutor，不做跨教材整合报告 |
| [AMBOSS AI Mode Learning](https://support.amboss.com/hc/en-us/articles/43601233276689-AI-Mode-Learning-FAQs) | 把 AI 放在学习流程内；答案之后给下一步资源、练习、Anki；强调 trusted content | PointPoint 右侧可以给“下一步教学动作”：保留、合并、补充节点、生成练习 | 依赖自有闭源知识库，不解决教师上传教材后的整合 |
| [Lecturio AI Tutor](https://www.lecturio.com/medical/ai-tutor/) | Socratic guidance、实时反馈、QBank 场景内 reasoning support | 教师反馈对话不能是闲聊，应推动学生/教师理解“为什么这样合并/删除” | 以题库训练为主，不是教材结构生产 |
| [ScholarRx Bricks with TAI](https://docs.scholarrx.com/docs/beta-feature-docs/bricks-create/create-bricks-with-tai) | 把 PPT/PDF/想法转成 learning objectives、outline、case-based bricks，并保留教师编辑权 | PointPoint 报告可以生成 learning objectives、教学大纲、案例化讲解 | 偏内容创作，不强调跨源证据冲突和压缩理由 |
| [Coursera Coach](https://blog.coursera.org/coach-wins-newsweek-ai-impact-award/) | course-material grounded personal tutor；大规模学习者使用数据；多语言 | 证明“课程材料内 AI tutor”有强需求，但 PointPoint 应服务教师建课而不仅学生问答 | 平台课程上下文，不处理教材合并 |
| [Google Learn About](https://support.google.com/websearch/answer/15662709?hl=en) | misconceptions、stop and think、test your knowledge、图片/材料输入 | PointPoint 的节点卡可带“常见误区/停下来想/检测问题” | 泛学习产品，不是教材源证据工作台 |
| [Khanmigo](https://khanmigo.ai/) | Socratic tutoring 和教师工具 | 借“引导而非直接给答案”的教育语气 | 不是 source-first 教材压缩 |
| [岐问杏林 MedicNex](https://inc.ybu.edu.cn/info/1060/1659.htm) | 国内医学教育智能体，融合权威教科书、临床指南、病例，多场景支持 | 说明国内医学教育 AI 已经在做“权威知识整合 + 医学学习/病例推理” | 公开信息没有体现跨教材压缩、图谱审阅和决策可撤销 |
| [北大多角色 AI 临床思维训练系统](https://scme.bjmu.edu.cn/xwdt/547123108a54414d8dcfbcd78c49b622.htm) | AI 助学工具 + AI 虚拟患者；RAG + 权威教材；虚拟患者/教师/考官角色 | 可作为 P2 扩展：整合图谱驱动虚拟教师或病例学习 | 临床思维训练，不是学科教材整合主任务 |

### D. 临床证据 / 医学知识问答产品

这些产品不是 PointPoint 主竞品，但代表医学 AI 的信任标准。

| 产品 | 可借鉴点 | PointPoint 应避免 |
|---|---|---|
| [ClinicalKey AI](https://www.elsevier.com/products/clinicalkey/clinicalkey-ai) | 每个回答链接证据；实时 citation validation；clinician-in-the-loop 评估；RAG over copyright-cleared sources | 不要做诊断/治疗建议；只做教材学习和教学整合 |
| [OpenEvidence](https://www.openevidence.com/) | 医生用文献证据问答，强调快速可信答案 | 不要把产品定位成医生决策工具 |
| [UpToDate Expert AI](https://www.wolterskluwer.com/en/solutions/uptodate/ai-clinical-decision-support) | 专家知识库 + 临床工作流 | 不要承诺临床实时决策 |
| [Doximity GPT](https://blog.doximity.com/articles/doximity-gpt-faster-full-sources-and-peer-reviewed) | 医生场景内的问答、文档、患者说明、引用来源 | 不要复制医生网络/临床文书定位 |
| [VisualDx](https://www.visualdx.com/) | 图像/可视化医学知识库 | 可借鉴图文导航，但不做视觉诊断 |

### E. 通用 AI 学习与知识整理工具

| 产品 | 可借鉴点 | PointPoint 的差异化 |
|---|---|---|
| Quizlet AI / Knowt / Anki 插件 | 从材料生成 flashcard、quiz、复习计划 | 只可做辅助 tab；主线仍是知识整合决策 |
| Mapify / GitMind / XMind AI | PDF/视频/网页转 mind map | 可借鉴图谱导出和分享，但知识图谱必须带证据/关系/压缩理由 |
| Heptabase / Obsidian Graph / Logseq | 视觉化知识管理、双链、空间白板 | 可借鉴空间化理解，但不适合比赛主路径 |
| ChatPDF / Humata / AskYourPDF / Sharly / Unriddle | 快速 PDF 问答 | 这是最低配竞品；PointPoint 必须明显超出“问 PDF” |

## 行业最佳实践

### 1. Source-first，而不是 chat-first

NotebookLM 明确把 source 当成上传后的静态副本，模型基于用户提供的 sources 作答，并允许选择具体来源。PointPoint 应该把“7 本教材源面板”放在第一屏左侧，所有图谱节点、RAG 答案、整合决策都必须回源到教材、章节、页码、chunk。

落地动作：

- 每个 chunk 保留 `book_id / book_title / chapter / page / text_span`。
- 每个 node 保留 `source_spans[]`。
- 每个 merge/remove/keep 决策保留 `evidence_spans[]`。
- UI 中“看原文”是一级动作，不藏在调试面板。

### 2. 检索用 hybrid，不要只用向量

Consensus 公开说明其搜索结合 semantic search 和 BM25，再用质量信号/大模型重排。教材场景也一样：纯向量容易漏医学术语、缩写、英文别名；纯关键词又错过同义概念。

5 小时版本：

- SQLite FTS5 / BM25 做 baseline。
- embedding 可选；来不及时用 alias + BM25 + LLM rerank。
- 对跨书对齐先生成候选 pair，再让 LLM 判断 merge/keep/remove，避免全量两两比较。

### 3. 每个结论拆成 claim，再做证据校验

RAGAS 的 faithfulness 指标本质是：把回答拆成 claims，看每个 claim 是否被 retrieved context 支持。ClinicalKey AI 也强调 citation validation。PointPoint 的 RAG 和整合报告都应该用 claim-level support ratio，而不是只在段末贴几个引用。

落地动作：

- 报告页显示 `citation_coverage`、`supported_claims / total_claims`。
- 对删除节点给 `not_core / duplicate / outside_scope / low_confidence` 类型理由。
- 找不到证据时拒答或标记 `not_found`。

### 4. Human-in-the-loop 是核心，不是附加

Elicit 的筛选和抽取允许人编辑标准、理由和模板；Knodegraph 抽取后先进入 staged review；ScholarRx TAI 让教师逐步审阅 learning objectives / outline / content。正式赛题明确要求教师多轮对话修改整合决策，因此 PointPoint 应把人类审阅做成主流程。

落地动作：

- 决策列表不是日志，而是可编辑表格。
- 每条决策支持 `accept / split / merge_again / restore / edit_reason`。
- 教师反馈后图谱、压缩统计、报告同步更新。

### 5. 教学产品不要只给答案，要给下一步动作

Osmosis AI、AMBOSS AI Mode、Lecturio AI Tutor 都把“答案之后的动作”做得很重：生成 flashcard/quiz、推荐内容、Socratic 追问、进入下一步练习。PointPoint 可以把这一点转成教师视角：

- 这个节点应保留为核心知识点吗？
- 是否需要补一个 prerequisite？
- 是否生成一张教学卡？
- 是否形成一个案例链？
- 是否加入整合报告？

### 6. 图谱必须服务任务，而不是装饰

GraphRAG local search 同时用 KG 与原文 chunk，CortexOS 把图谱变成学习路径，Knodegraph 支持编辑和导出。PointPoint 的图谱要表现：

- 不同教材颜色。
- 节点频次/来源数。
- merge 后的核心节点和被吸收节点。
- remove 的节点可灰显/恢复。
- 点击节点显示原文、所属决策和影响报告段落。

### 7. 报告要像审计文件，不像 AI 作文

Elicit 的系统综述报告包含方法、筛选流程、表格和来源；赛题也要求整合报告。PointPoint 报告应包含：

- 输入教材与解析统计。
- 节点/边/来源覆盖。
- 压缩口径与压缩比。
- merge/keep/remove 决策摘要。
- 3-5 个案例。
- 教学完整性说明。
- 局限和未解决冲突。

## 已有产品没有充分做出来的机会形态

### 1. 教材整合版 NotebookLM

已验证需求：NotebookLM 式 source-first 工作台受欢迎，学习材料上传和引用回答是强需求。

未被充分满足：NotebookLM 仍是 source notebook，不是“多教材整合生产线”。它不把多个教材的重复概念、同名异义、章节层级差异转成可审阅的 merge/remove/keep 决策。

PointPoint 机会：做成“教材源 + 整合决策 + 教师反馈 + 报告导出”的教学内容生产台。

### 2. 教材版 Elicit / PRISMA

已验证需求：Elicit 证明证据综合、筛选、抽取、报告是一条高价值流程。

未被充分满足：目前系统综述面向论文，不面向“把多本教材压缩成课程精华教材”。

PointPoint 机会：把教材知识点当作 paper records，把合并/删除当作 screening decision，生成可审计教学综述。

### 3. 教材知识图谱 Pull Request

已验证需求：Knodegraph 的 staged review、undo/redo 和导出说明“AI 抽图谱后人工审阅”是自然交互。

未被充分满足：没有看到面向教师的“图谱合并 PR”：AI 提交一组跨教材合并建议，教师像 review 代码一样逐条 accept / request changes / revert。

PointPoint 机会：这非常贴合赛题的教师多轮反馈，且演示效果强。

### 4. 30% 教学压缩守门员

已验证需求：学习工具都在做摘要、high-yield、must-know。

未被充分满足：很少有产品把“压缩率”和“教学完整性”同时作为可见指标。普通摘要会删掉先修逻辑，普通图谱又不关心篇幅。

PointPoint 机会：建立双指标：

- 内容压缩比 = 整合摘要字数 / 原文有效字数。
- 图谱压缩比 = 整合后核心节点 / 整合前节点。

同时给出“被删内容是否影响教学链路”的风险提示。

### 5. 同名异义 / 别名冲突雷达

窄领域例子：

- 医学里“休克”在病理生理、外科、急诊里的侧重点不同。
- “炎症介质”“细胞因子”“发热”跨生理、病理、微生物、传染病关联。
- 药理、病理、病生对同一概念的定义粒度不同。

未被充分满足：多数 tutor 直接解释概念，不主动展示“不同教材如何定义、是否冲突、哪些只是补充”。

PointPoint 机会：节点详情里增加 `same_name_different_scope`、`alias`、`definition_delta` 标签。

### 6. 先修链断裂检测器

已验证需求：CortexOS 强调 prerequisite relationships；医学教育工具强调从基础到临床推理。

未被充分满足：很少有工具在压缩教材时提醒“这个节点删掉后，后面的机制链会断”。

PointPoint 机会：对 remove 决策加 `prerequisite_risk`，例如删除“炎症介质”会影响“发热机制”的解释完整性。

### 7. 误区雷达 + 教材证据修复

已验证需求：Google Learn About、Osmosis、Lecturio 都强调 misconceptions、reasoning、clarification。

未被充分满足：多数工具帮助学生学习，但不把学生错误答案映射到跨教材知识图谱的缺口。

PointPoint 机会：把“错误学生答案”拆成 claims，定位到缺失节点、错误关系、证据不足，并给出教材出处修复。

### 8. 教师备课材料生成器

已验证需求：ScholarRx TAI 证明把材料转 learning objectives、outline、case-based content 有价值。

未被充分满足：它是内容生成器，不是从多本教材先压缩/去重后再生成备课材料。

PointPoint 机会：从整合图谱一键生成：

- 课程目标。
- 45 分钟教案。
- 必讲/可略讲节点。
- 案例引入。
- 课后问题。

### 9. 图谱驱动虚拟教师 / 虚拟考官

已验证需求：北大多角色 AI 临床思维训练系统、Lecturio 的 Socratic tutoring 都说明互动训练有反响。

未被充分满足：虚拟教师通常直接基于题库或病例，不基于“本课程整合后的知识图谱”。

PointPoint 机会：把整合图谱作为虚拟教师的问题空间，追问只围绕核心节点和先修链展开。

### 10. 多学科通用“教材差异合并器”

正式赛题强调通用性。医疗只是验证样例。可扩展的窄领域包括：

- 法学：多本教材 + 法条 + 司法解释的定义差异与适用边界。
- 会计：准则、教材、案例题之间的概念对齐。
- 土木/安全工程：教材、规范、事故案例之间的必备链路。
- 生物信息：教材、paper、数据库 schema 的术语对齐。
- 药学：药理、药化、临床用药指南之间的机制与适应症差异。
- 护理：基础护理、内外科护理、操作规程之间的知识合并。
- 计算机基础课：数据结构、操作系统、计网、数据库之间的先修关系图谱。

这类领域都需要“多教材/多规范合并、保留出处、教师可改、报告可交付”，而不是单纯问答。

## 对 5 小时比赛的优先级建议

### P0 立刻做

1. 竞品差异化主张：`不是医学问答，而是教材整合决策工作台`。
2. 页面布局：左教材源，中图谱，右决策/RAG/教师反馈/报告 tabs。
3. 决策账本：至少 10-30 条 merge/keep/remove 样例，带 reason、confidence、source。
4. 图谱交互：节点点击显示来源、原文片段和相关决策。
5. RAG：回答带教材/章节/页码，找不到拒答。
6. 教师反馈：能修改一条决策，并同步图谱/统计/报告。
7. 报告：真实读取系统状态，输出 `report/整合报告.md`。

### P1 可加分

1. 同名异义/别名冲突雷达。
2. 先修链断裂风险。
3. 误区雷达/学生答案审计。
4. 课程目标/教案生成。
5. 图谱导出 JSON/CSV/PNG。

### P2 展示型创新

1. 图谱 PR / Review mode。
2. 虚拟教师基于整合图谱追问。
3. 章节级 global search：问“这 7 本书对炎症的教学主线是什么”。
4. 教师对比两个压缩策略：保守版 vs 高压缩版。

## 推荐一句话定位

PointPoint 是一个面向教师的多教材知识整合工作台：它把多本教材解析成可追溯知识图谱，自动生成跨教材合并/保留/删除决策，在不超过 30% 的压缩目标下保留教学完整性，并允许教师通过对话审阅和修改整合结果。

## Sources Checked

- Official local baseline: `docs/research/official-prompt-analysis-2026-05-10.md`
- Local prior KB: `docs/knowledge/hackathon-reference/`
- NotebookLM source model: https://support.google.com/notebooklm/answer/16215270?co=GENIE.Platform%3DDesktop&hl=en
- Elicit systematic review workflow: https://elicit.com/solutions/literature-review
- Consensus search/retrieval explanation: https://help.consensus.app/en/articles/9922673-how-consensus-works
- Osmosis AI: https://www.osmosis.org/features/osmosis-ai
- AMBOSS AI Mode Learning: https://support.amboss.com/hc/en-us/articles/43601233276689-AI-Mode-Learning-FAQs
- Lecturio AI Tutor: https://www.lecturio.com/medical/ai-tutor/
- ScholarRx TAI: https://docs.scholarrx.com/docs/beta-feature-docs/bricks-create/create-bricks-with-tai
- Coursera Coach: https://blog.coursera.org/coach-wins-newsweek-ai-impact-award/
- Google Learn About: https://support.google.com/websearch/answer/15662709?hl=en
- CortexOS: https://www.swiftintellect.com/cortexos
- Knodegraph: https://knodegraph.com/
- Microsoft GraphRAG query modes: https://microsoft.github.io/graphrag/query/overview/
- LightRAG: https://github.com/HKUDS/LightRAG
- LlamaIndex CitationQueryEngine: https://developers.llamaindex.ai/python/examples/query_engine/citation_query_engine/
- RAGAS faithfulness: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/
- ClinicalKey AI: https://www.elsevier.com/products/clinicalkey/clinicalkey-ai
- 延边大学“岐问杏林”: https://inc.ybu.edu.cn/info/1060/1659.htm
- 北大医学部多角色 AI 临床思维训练系统: https://scme.bjmu.edu.cn/xwdt/547123108a54414d8dcfbcd78c49b622.htm
