# 浙大 AI 极速黑客松深度调研 V2：命题方、真实痛点、题型生成器与作战题库

Date: 2026-05-09
Owner: Codex
Purpose: Push beyond first-pass forecast into a build-ready research map for the 2026-05-10 live prompt.

## 0. Brutal Executive Take

这次赛题最可能不是“医疗 AI 应用泛泛做一个”，而是一个被多方目标共同约束出来的现场命题：

- 对组织方：必须能证明浙大学生可以用 AI 工具在 5 小时内独立把一个真实问题做成可运行作品。
- 对未来学习中心：必须体现 AI 赋能学习、科研训练、跨学科项目式学习，而不是纯商业 demo。
- 对 MiniMax / 阿里云 / 魔搭：最好天然使用 agent、RAG、工具调用、工作流、模型社区或云部署。
- 对 5 月 11 日展示：必须正向、安全、可解释、可展示，不能有“AI 乱看病、乱开药、处理真实隐私”的风险。
- 对 0 路演评审：作品必须自己解释价值，所以输出形态必须是行动卡、流程卡、证据卡、风险卡、任务队列、对比结果，而不是一个聊天框。

因此，最佳备战方向不是“准备很多点子”，而是准备一套通用 Agent 产品骨架：

> 健康材料输入 -> 结构化抽取 -> 证据/指南/知识检索 -> 风险分层 -> 任务/脚本/清单生成 -> 安全边界校验 -> 可导出行动卡。

现场命题无论落到体检报告、出院随访、慢病、药物、科普、科研、临床试验、文书质控，大概率都可以套这个骨架。

## 1. What Was Shallow In V1

V1 的问题：

1. 只列出了“可能题目”，没有解释命题方为什么会这样出。
2. 对“医疗、生物、医药”的产业场景没有拆到真实工作流。
3. 没有把政策场景、浙江本地医疗 AI 语境、赞助商能力和现场评分机制合并建模。
4. 没有把痛点和“痒点”分开。痛点是必须解决的问题，痒点是让评委一眼记住的体验。
5. 没有给出足够可操作的赛前资产：样例数据、UI 模块、Agent steps、guardrails、fallback paths。

V2 补齐：

- 从命题方动机反推题面。
- 从官方卫生健康 AI 场景指引抽取可落地题型。
- 从真实医护/患者/科研工作流抽取任务闭环。
- 从 5 小时单人约束筛掉不可做题。
- 产出“现场题型生成器”和“可直接开干题卡”。

## 2. Source Map And Reliability

### 2.1 Hard Sources

1. 招募文案：用户提供，作为赛事硬约束。
2. 拓途浙享 `/hackathon` 前端：确认报名页默认强调 5 小时、个人、0 路演、AI 全栈、可运行作品、AI Coach。
3. 拓途浙享 `/future-learning-center` 前端：出现“浙江大学未来学习中心”“智能生命健康”“问题揭榜报名”，说明方向不是泛医疗商业应用，而是问题驱动、未来学习、医学交叉。
4. 国家卫健委《卫生健康行业人工智能应用场景参考指引》：官方列出 84 类 AI 医疗场景，覆盖医疗服务管理、基层公卫、健康产业、医学教学科研。
5. 国家卫健委《2024 年我国卫生健康事业发展统计公报》：2024 年全国医疗卫生机构总诊疗人次 101.5 亿，一二级医院和基层医疗卫生机构 67.6 亿，占 66.6%。
6. 国家卫健委 2025 基本公共卫生服务通知：2025 年基本公共卫生服务重点聚焦“一老一小”、高血压、2 型糖尿病、慢阻肺、儿科精神卫生、体重管理。
7. 浙大 AI STEP：依托未来学习中心，推动学生参与 AI 深度融合科研训练，强调从知识学习到创新能力塑成。
8. 浙江“未来医院”报道：浙江场景强调以人民健康为中心、全景智能、数字孪生、新服务、新管理、新科研。

### 2.2 Pattern Sources

1. Georgetown H2AI 2025：真实医疗 AI 黑客松题型包括 schedule optimization、call scripts、mental health、pediatrics health education、patient safety、AI-powered compliance。
2. ACUHIT 2026：题型聚焦从 lab results、vitals、doctor notes、discharge reports 等非结构化健康数据中抽取临床洞察。
3. 浙大一院癌痛出院随访系统论文：智能出院随访已在 95 个癌痛相关病房应用，随访完成率、及时率、自动随访率、异常报告处理等都是可验证指标。

### 2.3 Sponsor Capability Sources

1. MiniMax 文档：支持 function calling / tool use，适合做 agent 调用外部工具。
2. 阿里云百炼文档：智能体应用、工作流应用、知识库检索、插件、文件上传和 API 调用是核心能力。
3. 魔搭/ModelScope 语境：开源模型和模型社区，适合“模型能力 + 应用封装”的现场叙事。

## 3. Core Inference: The Live Prompt Will Be A Controlled Agent Workflow

### 3.1 Why It Will Not Be Pure Diagnosis

纯诊断题不适合这场比赛：

- 高医疗风险：非医学背景参赛者多，且比赛允许通用 AI 工具。
- 真实数据不可用：5 小时现场无法合法接入真实 EMR、影像、检验系统。
- 评审困难：诊断正确性需要医学专家和标准答案，不适合 0 路演快速评审。
- 5 月 11 日展示风险：教育部展示更适合“AI 帮人学习/服务/减负”，不适合“学生做 AI 医生”。

### 3.2 Why It Will Be Agentic

招募文案明确说“用 AI agent 解决实际问题”，不是“调用一次模型”。命题会倾向要求：

- 多步骤任务拆解。
- 调用外部知识、文件、工具或 API。
- 生成结构化输出。
- 展示过程轨迹。
- 对风险做分级或交给人工。

所以最稳的作品一定要有可视化 agent trace：

1. 已读取材料。
2. 已抽取关键信息。
3. 已匹配知识库/规则。
4. 已生成行动建议。
5. 已完成安全检查。
6. 已输出可执行结果。

### 3.3 Why It Will Favor “Material To Action”

5 小时、单人、0 路演意味着题目必须能靠样例输入和输出判断完成度。命题方最可能给：

- 一份体检报告。
- 一段出院小结。
- 一份药物清单。
- 一段临床试验说明。
- 一组患者随访记录。
- 一篇医学论文摘要。
- 一份医学教育材料。
- 一段病历/文书。

然后要求把它变成：

- 患者能懂的解释。
- 医护能执行的脚本。
- 科研人员能用的证据表。
- 管理者能看的风险看板。
- 学生能学习的病例训练。
- 家属能照护的提醒计划。

## 4. Official Scenario Crosswalk

下面是国家卫健委 AI 医疗 84 场景中，与 5 小时黑客松最匹配的官方场景。分数不是行业价值，而是“现场命题概率 x 可做性”。

### 4.1 Very High Fit

#### A. 智能健康管理 / 智能慢性病管理

官方场景含义：

- 聚合居民健康信息，做风险评估、健康宣教、分层分类管理。
- 对高血压、糖尿病、结核病、癌症、脑卒中等生成干预计划。
- 慢病管理要求采集基础信息、诊疗、用药、生活习惯，生成个性化管理方案，促进“防、查、诊、疗、养”闭环。

黑客松翻译：

- 输入：体检报告 + 生活习惯 + 慢病史。
- 输出：风险分层、7 天行动计划、复查提醒、问医生清单。
- MVP 难度：低到中。
- 风险：避免诊断和处方。

#### B. 医学科普智能生成 / 医学教学资源智能生成

官方场景含义：

- 用医学基础垂直大模型构建科普知识体系。
- 生成医学科普文章、视频脚本、真实案例解说。
- 根据用户画像定制个性化健康科普内容，补充在线问答和模拟诊断游戏。

黑客松翻译：

- 输入：疾病/检查/药物/报告。
- 输出：患者版、家属版、医学生版三层解释 + 小测验 + 误解纠正。
- MVP 难度：低。
- 展示价值：非常高，和未来学习中心强相关。

#### C. 智能患者招募 / 临床试验辅助

官方场景含义：

- 基于入院信息、医生文书、检验检查、影像、病理、生物标志物等多源数据，利用语言大模型理解和抽取，匹配临床试验入排标准。
- 强调脱敏、权限隔离、过程监管。

黑客松翻译：

- 输入：临床试验入排标准 + 模拟患者摘要。
- 输出：匹配度、缺失信息、需人工确认项、患者友好版解释。
- MVP 难度：中。
- 亮点：医药方向强，但比药物发现更容易做。

#### D. 智能医疗文书质控辅助

官方场景含义：

- 使用 NLP、知识抽取、语言大模型，实时监控医疗文书完整性、合理性、规范性。

黑客松翻译：

- 输入：模拟病历/出院指导/随访记录。
- 输出：漏项、矛盾、风险词、待补证据、修改建议。
- MVP 难度：中低。
- 安全性：高，因为是辅助质控，不是直接治疗。

### 4.2 Medium-High Fit

#### E. 基层全科医生智能辅助决策

官方场景包括基层常见病、慢病诊疗指南，辅助完成门急诊病历书写、下一步检验检查、用药、转诊等。

黑客松可做子集：

- 不做诊断推荐。
- 改做“基层接诊前问诊清单 + 转诊红旗 + 文书辅助”。

#### F. 智能文献挖掘分析 / 医学科研智能辅助

官方场景包括文献检索、前沿热点归纳、结构化综述、科研流程一体化分析。

黑客松可做子集：

- 输入一个疾病/基因/药物。
- 输出证据矩阵、候选假设、缺证据点、下一步实验。

#### G. 智能药物研发 / 智能药品临床综合评价辅助

官方场景很大，但 5 小时内不能真做筛药。可做：

- 药品说明书/临床研究摘要证据抽取。
- 药物安全性、适宜性、可及性多维表。
- 药物-适应症-研究证据卡。

### 4.3 Medium Fit

#### H. 智能心理自助 / 学生心理健康管理

校园场景强，但风险高。可做：

- 压力自评 + 校园资源导航 + 危机转人工。
- 不做治疗、不做诊断、不做深度情绪依赖型陪伴。

#### I. 医院运营管理 / 排程 / 停车 / 物资 / 后勤

现场可做，但不如患者/医护场景有大健康情感冲击。适合题目明确要求“医院管理”时切入。

## 5. Pain And Itch Map By Persona

### 5.1 患者

真实痛点：

- 医疗材料读不懂：体检报告、检验单、影像报告、药品说明书、出院小结。
- 不知道下一步：挂什么科、复查什么、什么时候复查、问医生什么。
- 被异常值吓到，或反过来忽略真正危险信号。
- 上网搜索信息过载，越搜越焦虑。

痒点：

- 一份报告变成 3 张卡：我现在最该关注什么、我下次就医要问什么、什么情况要马上就医。
- 医学术语一键切换“我能听懂的话”和“医生沟通版”。
- 自动生成复查日历和家属转发版。

高概率题卡：

- 报告行动卡 Agent。
- 检查前准备 Agent。
- 患者问医生清单 Agent。

### 5.2 家属 / 照护者

真实痛点：

- 家属承担真实执行：买药、提醒服药、陪诊、记复查、解释医嘱。
- 老人多病共存，信息散在多个报告和医生口头说明中。
- 家属怕漏事，尤其怕“医生说过但我忘了”。

痒点：

- 把出院小结转成家庭照护 SOP。
- 自动按今天、3 天内、1 周内、1 月内分任务。
- 风险信号不是医学术语，而是“出现这些情况直接联系医生/急诊”。

高概率题卡：

- 家属照护任务板。
- 老年慢病复查提醒。
- 家庭用药日历。

### 5.3 护士 / 随访人员

真实痛点：

- 出院随访重复度高，电话脚本、宣教、异常记录、复查提醒都靠人。
- 异常患者真正需要人工，正常患者也消耗大量时间。
- 记录分散，难以形成数据闭环。

痒点：

- 自动把出院小结生成第 3/7/14/30 天随访脚本。
- 患者回复自动分为正常、需提醒、需人工、需紧急。
- 护士只看异常队列。

真实证据：

- 浙大一院癌痛出院随访系统已证明随访系统能提升随访效率，并有自动随访率、异常报告率、异常处理率等可评估指标。

高概率题卡：

- 出院随访脚本 Agent。
- 护士异常队列 Agent。
- 癌痛/术后/慢病专病随访 Agent。

### 5.4 基层全科医生

真实痛点：

- 基层承担大量常见病、慢病管理和公共卫生服务。
- 数据、指南、病历书写、随访、用药审核都压在较少人手上。
- AI 直接替代医生会被抵触，辅助问诊和文书反而更容易接受。

痒点：

- 预问诊把患者主诉、既往史、用药、红旗信号整理好。
- 自动生成规范病历草稿和待确认项。
- 不是替医生判断，而是提醒“缺什么信息”。

高概率题卡：

- 基层预问诊 + 转诊红旗 Agent。
- 慢病随访摘要 Agent。
- 门诊文书漏项检查 Agent。

### 5.5 医学生 / 非医学专业学生

真实痛点：

- 医学知识门槛高，普通 AI 回答容易把学习者带偏。
- 病例学习需要循序渐进、追问和反馈。
- 跨专业黑客松参与者也需要快速理解赛题背景。

痒点：

- 一个病例自动变成角色扮演、考题、分层解释。
- 模拟患者会主动补充症状，但不会泄露答案。
- 系统能指出学生问诊漏了什么。

高概率题卡：

- 模拟患者问诊训练 Agent。
- 医学科普/病例学习 Tutor。
- 医学生 OSCE 练习助手。

### 5.6 医学科研 / 生物医药学生

真实痛点：

- 文献、基因、药物、临床试验、数据库分散。
- 新手不知道先查什么，老手耗时在整理。
- 大模型会编造引用，需要证据链。

痒点：

- 输入疾病/靶点，输出“证据矩阵 + 假设 + 下一步实验”。
- 结果不是综述长文，而是可点击证据卡。
- 能标记证据强弱和缺口。

高概率题卡：

- 疾病-靶点-药物证据 Agent。
- 临床试验入排标准解析 Agent。
- 文献热点雷达 Agent。

### 5.7 医院管理者 / 公共卫生人员

真实痛点：

- 医疗资源紧张，基层、慢病、老年健康、筛查、随访都需要分层。
- 数据可得但碎片化，报告和表格产生得多，转化成管理动作少。

痒点：

- 一批记录自动生成风险分层地图。
- 异常队列优先处理。
- 自动生成月报和改进建议。

高概率题卡：

- 公卫随访任务分层 Agent。
- 慢病筛查风险分层看板。
- 医疗文书/费用/风险质控看板。

## 6. Reality Pain Ranking

### Rank 1. 报告读不懂，行动不会做

为什么真：

- 几乎所有患者都会拿到报告。
- 报告的医疗价值不在“解释名词”，而在转成下一步行动。
- 评委可以马上理解，因为每个人都有体检经历。

最强 demo：

- 上传模拟体检报告。
- 系统抽取异常项。
- 生成“非诊断行动卡”：复查、生活方式、就诊问题、红旗信号。

必须避免：

- “你得了 X 病”。
- “吃 X 药”。

### Rank 2. 出院后没人接住

为什么真：

- 出院不是治疗结束，而是责任从医院转向患者/家属。
- 随访、用药、复查、异常上报需要持续管理。
- 护士端有明确工作减负价值。

最强 demo：

- 输入出院小结。
- 自动生成随访脚本和患者回复分类。
- 显示护士异常工作台。

### Rank 3. 慢病靠长期执行，不靠一次问答

为什么真：

- 官方基本公共卫生服务继续聚焦高血压、糖尿病、慢阻肺等慢性病。
- 慢病难点是依从性、复查、生活方式、家庭执行。

最强 demo：

- 输入慢病档案和最近数据。
- 输出 7 天行动计划 + 复查提醒 + 依从性打卡。

### Rank 4. 临床试验/科研信息看不懂，匹配不了

为什么真：

- 医药方向需要体现“生物、医药”，但真实研发太重。
- 临床试验入排标准、患者材料、文献证据抽取非常适合 LLM。

最强 demo：

- 输入 trial criteria + 3 个模拟患者。
- 输出匹配/不匹配/缺失信息/需医生确认。

### Rank 5. 文书/记录/科普材料容易漏项和不规范

为什么真：

- 文书质控、科普合规和患者安全风险低、可解释、可审计。
- 对评委来说能看到“AI 不替医生，而是减少错误”。

最强 demo：

- 输入一段出院指导。
- 标红漏项、矛盾项、风险词。
- 输出修订版。

## 7. Topic Probability Matrix

| Topic Family | Probability | Pain | Feasibility | Demo Power | Safety | Why |
|---|---:|---:|---:|---:|---:|---|
| 体检/检验报告行动卡 | 0.82 | 5 | 5 | 5 | 4 | 全民共情，材料到行动闭环清晰 |
| 出院随访/慢病管理 | 0.78 | 5 | 4 | 5 | 4 | 官方和真实临床场景都强 |
| 医学科普/未来学习 Tutor | 0.72 | 4 | 5 | 4 | 5 | 未来学习中心强相关 |
| 医疗文书/患者安全质控 | 0.66 | 4 | 4 | 4 | 5 | 低风险、高专业感 |
| 临床试验匹配/科研证据 | 0.62 | 4 | 3 | 5 | 4 | 生物医药感强，但数据结构稍复杂 |
| 药物说明书/用药整理 | 0.58 | 4 | 4 | 4 | 3 | 痛点强，但相互作用判断风险高 |
| 校园心理/健康自助 | 0.45 | 4 | 4 | 4 | 2 | 校园相关，但安全风险较高 |
| 医院排程/运营优化 | 0.42 | 3 | 4 | 3 | 5 | 可做但大健康情绪冲击较弱 |
| 医学影像/诊断模型 | 0.25 | 5 | 1 | 4 | 1 | 行业价值高，现场不可控 |
| 药物发现分子设计 | 0.22 | 4 | 1 | 4 | 4 | sponsor fit 强，5 小时难做真 |

## 8. Live Prompt Generator

命题方大概率会用这样的结构生成题面：

> 给定某类用户，在某个大健康场景中，面对某种分散/复杂/非结构化信息，请设计并部署一个 AI agent，帮助用户完成从信息理解到行动建议的闭环。要求作品可运行、可交互、结果可解释、风险可控。

变量池：

### User

- 普通患者。
- 老年慢病患者家属。
- 基层全科医生。
- 护士/随访人员。
- 医学生。
- 医学科研学生。
- 临床试验协调员。
- 医院管理人员。

### Material

- 体检报告。
- 检验单。
- 出院小结。
- 药物清单。
- 病例摘要。
- 科普文章。
- 临床试验入排标准。
- 医学论文摘要。
- 随访记录。

### Agent Job

- 解释。
- 抽取。
- 分层。
- 检索。
- 匹配。
- 质控。
- 生成脚本。
- 生成计划。
- 生成学习任务。
- 生成风险提醒。

### Artifact

- 行动卡。
- 随访脚本。
- 风险分层表。
- 文书质控报告。
- 证据矩阵。
- 患者友好解释。
- 复查日历。
- 护士任务队列。
- 医学生问诊反馈。

## 9. Build-Ready Prompt Cards

### Card 1. 报告行动卡 Agent

Possible live prompt:

> 开发一个 AI agent，帮助用户理解体检/检验报告，识别需要关注的异常项，生成下一步就医准备和复查提醒。

Product:

- Name: 健康行动卡
- Target: 普通用户 + 家属。
- Core promise: 报告不是结论，报告要变成行动。

Agent steps:

1. Parse report.
2. Extract indicators and values.
3. Normalize reference ranges.
4. Classify: normal / mild abnormal / needs follow-up / red flag.
5. Generate patient explanation.
6. Generate doctor-question list.
7. Generate follow-up calendar.
8. Safety guardrail.

UI:

- Left: upload/paste report.
- Center: agent trace.
- Right: action cards.
- Bottom: source and safety.

Demo data:

- CBC + liver/kidney + glucose/lipids.
- Include 3-5 abnormal values.

Winning detail:

- Add “给爸妈看的版本”和“给医生看的版本” switch.

### Card 2. 出院随访 Agent

Possible live prompt:

> 设计一个 AI agent，根据出院小结生成患者随访计划、随访脚本、异常情况识别和护士任务队列。

Product:

- Name: 出院不断线
- Target: 护士 + 患者/家属。
- Core promise: 把出院小结变成 30 天照护计划。

Agent steps:

1. Extract diagnosis, procedure, medications, review dates, warning signs.
2. Build follow-up schedule.
3. Generate patient messages.
4. Collect simulated patient responses.
5. Classify abnormal responses.
6. Route to nurse queue.

Winning detail:

- Use the浙大一院癌痛随访系统作为现实参照：自动随访、异常报告、及时处理都是真指标。

### Card 3. 慢病执行 Agent

Possible live prompt:

> 面向高血压/糖尿病等慢病患者，开发 AI agent，帮助用户从健康数据和生活习惯中生成个性化管理计划，并提高依从性。

Product:

- Name: 慢病小队长
- Target: 老年患者 + 家庭医生。
- Core promise: 不是再讲一遍知识，而是每天提醒你做对一件事。

Agent steps:

1. Intake: BP/glucose, age, medication, lifestyle.
2. Risk status summary.
3. Weekly goals.
4. Medication/reminder schedule without changing prescriptions.
5. Follow-up questions for doctor.
6. Behavior nudges.

Safety:

- 不改处方，不判断药物剂量。
- 异常值只建议复测/就医/联系医生。

### Card 4. 临床试验匹配 Agent

Possible live prompt:

> 构建一个 AI agent，帮助研究者从临床试验入排标准和患者摘要中初筛潜在受试者，并标记需要人工确认的信息。

Product:

- Name: TrialMatch Lite
- Target: 临床研究协调员 / 医学生。
- Core promise: 入排标准不再靠人逐字比对。

Agent steps:

1. Parse inclusion/exclusion criteria.
2. Parse patient summary.
3. Map criteria to evidence.
4. Mark match / mismatch / unknown.
5. Generate missing-info checklist.
6. Generate patient-friendly explanation.

Why strong:

- 医药方向很明确。
- 不触碰治疗建议。
- 体现 LLM 语义抽取价值。

### Card 5. 医学科普 Tutor

Possible live prompt:

> 开发一个 AI 医学学习 agent，把复杂医学材料转化为不同人群能理解的学习路径，并通过互动问答检查理解。

Product:

- Name: 三层医学解释器
- Target: 患者、家属、医学生。
- Core promise: 同一份材料，三种理解深度。

Agent steps:

1. Read source material.
2. Identify key concepts.
3. Generate patient version.
4. Generate family action version.
5. Generate medical-student version.
6. Quiz user.
7. Detect misconception and remediate.

Why strong:

- 与未来学习中心/AI STEP 强相关。
- 安全。
- 容易展示。

### Card 6. 文书质控 Agent

Possible live prompt:

> 开发一个 AI agent，对医疗文书或健康服务记录进行完整性、规范性和风险检查。

Product:

- Name: 医疗文书安全网
- Target: 医生、护士、研究协调员。
- Core promise: 让遗漏、矛盾、风险词在提交前显形。

Agent steps:

1. Read document.
2. Detect required sections.
3. Check missing data.
4. Find contradictions.
5. Flag unsafe wording.
6. Suggest revision.
7. Produce audit log.

Winning detail:

- 做“问题证据定位”：每个问题对应原文片段。

### Card 7. 药物说明书转行动 Agent

Possible live prompt:

> 面向老人和家属，开发 AI agent，把药品说明书和药物清单转成可执行的服药提醒和医生咨询清单。

Product:

- Name: 家庭药盒助手
- Target: 家属/照护者。
- Core promise: 不替医生改药，只帮你不漏服、不误解、不忘问。

Agent steps:

1. Extract drug names, timing, cautions.
2. Build reminder schedule.
3. Detect duplicate names or unclear instructions.
4. Generate doctor questions.
5. Generate caregiver card.

Risk control:

- 不做相互作用硬判断，除非有可靠数据库。
- 相互作用相关内容写成“需向医生/药师确认”。

### Card 8. 公卫筛查分层 Agent

Possible live prompt:

> 开发一个 AI agent，面向基层公共卫生服务，对人群筛查记录进行风险分层和干预任务生成。

Product:

- Name: 基层健康分层台
- Target: 社区卫生服务中心。
- Core promise: 从一堆筛查记录到优先处理名单。

Agent steps:

1. Import simulated records.
2. Identify risk factors.
3. Assign tiers.
4. Generate outreach script.
5. Generate monthly summary.

Why possible:

- 更偏管理，但符合基层公卫政策。
- 如果题目有“公共卫生”，就优先用。

## 10. Red Team: What Will Lose

### Lose Pattern 1. Chatbox-only

只做一个“健康问答机器人”会输。因为：

- 没有 agent trace。
- 没有具体 artifact。
- 无法判断相对通用 ChatGPT 的增量。

### Lose Pattern 2. Overclaiming diagnosis

任何“判断你得了什么病”“推荐药物剂量”“替代医生”的表达都危险。

### Lose Pattern 3. Too much backend, no demo

5 小时单人赛，评委看的是可运行体验。不要把时间花在完整登录、数据库权限、复杂账户系统。

### Lose Pattern 4. Drug discovery fantasy

不要说“AI 发现新药”。5 小时能做的是证据抽取、候选关系、临床试验匹配，不是真药物研发。

### Lose Pattern 5. Public data without workflow

“我接了 PubMed/ClinicalTrials”不够。必须把检索结果变成决策：证据强弱、下一步实验、缺失信息、风险。

## 11. Killer Demo Pattern

每个高胜率作品都应该有 5 个屏幕状态：

1. Sample button: 一键载入真实风格的模拟材料。
2. Agent trace: 展示 5-7 步执行轨迹。
3. Structured extraction: 表格化关键信息。
4. Final artifact: 行动卡/脚本/证据矩阵/任务队列。
5. Guardrail and source: 显示安全边界和依据来源。

加分项：

- “患者版 / 医生版 / 家属版”切换。
- “正常用户 / 高风险用户”对比样例。
- “复制给微信 / 导出 PDF / 加入日历”。
- “人工确认项”而不是装作全自动。

## 12. Pre-event Asset Pack

### 12.1 Synthetic Sample Inputs

准备 8 份模拟材料：

1. 体检报告：血糖、血脂、肝肾功能、尿酸、血常规。
2. 检验单：甲状腺、血脂、HbA1c。
3. 出院小结：术后/肺炎/癌痛/糖尿病。
4. 药物清单：降压药、降糖药、止痛药、抗生素。
5. 临床试验标准：入组/排除/访视/不良事件。
6. 医学论文摘要：疾病-靶点-药物。
7. 健康科普文章：高血压/糖尿病/睡眠。
8. 医疗文书：带故意漏项和矛盾。

### 12.2 Code Architecture

Frontend:

- React/Vite single-page workbench.
- Components: InputPanel, AgentTrace, ExtractedFactsTable, ArtifactCards, SourcePanel, SafetyPanel.

Backend:

- FastAPI or Next API route.
- One `/api/run-agent` endpoint.
- Provider adapter for OpenAI-compatible API.
- Local JSON knowledge base.

Agent schema:

```json
{
  "scenario": "report_action_card",
  "input_type": "text",
  "facts": [],
  "steps": [],
  "risks": [],
  "artifact": {},
  "sources": [],
  "human_review_required": []
}
```

### 12.3 Guardrail Contract

Must enforce:

- Do not diagnose.
- Do not prescribe or change dosage.
- Do not claim emergency triage certainty.
- Do not process real identifying patient data in demo.
- Always separate “explanation”, “next question for doctor”, and “red flag seek care”.
- Mark model output as AI-generated / for learning and organization support.

## 13. If The Live Prompt Is Different

Use this mapping:

- If prompt says “患者/家属”：choose report action card, drug organizer, or discharge follow-up.
- If prompt says “医生/基层”：choose pre-visit intake, document QC, or chronic disease summary.
- If prompt says “护理/随访”：choose discharge follow-up.
- If prompt says “生物/药物/科研”：choose evidence matrix or trial matching.
- If prompt says “医学教育/未来学习”：choose tutor or simulated patient.
- If prompt says “医院管理”：choose scheduling/resource/risk dashboard.
- If prompt says “公共卫生”：choose screening and risk stratification.

Do not start from scratch. Rename the prepared shell and swap the agent prompt + sample data.

## 14. Final Bet

如果只能押一个方向：

> 做“出院/体检材料转行动”的 Agent 工作台。

Reason:

- 它覆盖患者、家属、基层、慢病、随访、文书、教育多条题面。
- 它能用 RAG/工具调用/结构化抽取体现 agent。
- 它能用合成数据 demo。
- 它医疗风险比诊断低。
- 它对教育部展示很友好：AI 让复杂健康信息变成可执行、可学习、可追踪的行动。

如果只能准备一个产品名：

> HealthAction Agent：把健康材料变成下一步行动。

## 15. Sources

- User recruitment brief, 2026-05-09.
- Event page: https://tuotuzju.com/hackathon
- Future Learning Center page chunk: https://tuotuzju.com/assets/FutureLearningCenter-5VCczIay.js
- 国家卫健委《2024 年我国卫生健康事业发展统计公报》: https://www.nhc.gov.cn/guihuaxxs/c100133/202512/f1c3a3c617484a27a1a26a468afbaeee/files/2024%E5%B9%B4%E6%88%91%E5%9B%BD%E5%8D%AB%E7%94%9F%E5%81%A5%E5%BA%B7%E4%BA%8B%E4%B8%9A%E5%8F%91%E5%B1%95%E7%BB%9F%E8%AE%A1%E5%85%AC%E6%8A%A5-20251201161542231.pdf
- 国家卫健委《卫生健康行业人工智能应用场景参考指引》: https://www.nhc.gov.cn/guihuaxxs/c100133/202411/3dee425b8dc34f739d63483c4e5c334c/files/1733227133524_47343.pdf
- 中国政府网，2025 年基本公共卫生服务工作通知: https://app.www.gov.cn/govdata/gov/202506/26/531639/article.html
- 国家发展改革委专家观点，人工智能支撑医疗卫生场景落地: https://www.ndrc.gov.cn/wsdwhfz/202512/t20251210_1402325.html
- 阿里云百炼应用简介: https://www.alibabacloud.com/help/zh/model-studio/application-introduction
- 阿里云百炼智能体应用: https://help.aliyun.com/zh/model-studio/single-agent-application
- MiniMax Function Call Guide: https://platform.minimax.io/docs/guides/text-function-call
- Georgetown H2AI 2025: https://meded.georgetown.edu/news-stories/medical-students-host-healthcare-hackathon-with-ai/
- ACUHIT 2026: https://acuhit.devpost.com/
- 浙江大学 AI STEP: https://ai.zju.edu.cn/2026/0112/c89504a3127572/page.htm
- 浙江未来医院报道: https://zjnews.zjol.com.cn/zjnews/202506/t20250609_31043115.shtml
- 李鹤等，智能化癌性疼痛患者出院随访系统的构建及应用，中华护理杂志 2024: https://zh.zhhlzzs.com/CN/Y2024/V59/I13/1562
