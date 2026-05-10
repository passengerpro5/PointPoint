# 01. Winning Hackathon Cases

Scope: 2025-05-10 至 2026-05-10 公开可检索的 AI x 医疗/大健康/医学教育/生物医学黑客松、挑战赛和优秀作品。少数边界案例用于产品启发，已标注。

## Highest-Value Patterns

- 获奖作品通常不是泛泛“健康助手”，而是一个具体任务流：筛查、转诊、康复参与、随访、临床记录、病案质控、医学学习。
- 医疗 AI 高分点常见于：结构化输出、可追溯证据、流程闭环、可视化、隐私/本地化、安全边界。
- 对 MedReason Atlas 最可借鉴的是 `claim/hypothesis extraction`、`evidence mismatch detection`、`visible workflow`、`education merit`、`local authoritative corpus`。

## Global And English-Language Cases

| Case | Time | Organizer | Winning Work | Shape | MedReason Atlas Takeaway | URL | Adoption |
|---|---:|---|---|---|---|---|---|
| Google MedGemma Impact Challenge | 2026-01 to 2026-03 | Google Research / Kaggle | EpiCast | MedGemma + multimodal/mobile public health signal extraction | Turn raw local observations into structured signals; Atlas can turn textbook snippets into structured mechanism nodes. | https://blog.google/innovation-and-ai/technology/health/med-gemma-impact-challenge/ | reference |
| Google MedGemma Impact Challenge | 2026-01 to 2026-03 | Google Research / Kaggle | Tracer | Hypothesis extraction from clinician notes, checked against labs | Direct analogy for answer audit: extract claims, verify against evidence, flag gaps/conflicts. | https://blog.google/innovation-and-ai/technology/health/med-gemma-impact-challenge/ | core |
| Google MedGemma Impact Challenge | 2026-01 to 2026-03 | Google Research / Kaggle | ClinicDX | Offline OpenMRS clinical AI with guideline RAG | Offline/local authoritative corpus is valued; Atlas can emphasize local 7-textbook closure. | https://blog.google/innovation-and-ai/technology/health/med-gemma-impact-challenge/ | reference |
| Google MedGemma Impact Challenge | 2026-01 to 2026-03 | Google Research / Kaggle | UniRad3s | Spot/segment/simplify radiology pipeline | Use a memorable 3-step product flow: locate evidence, explain mechanism, simplify for learner. | https://cds.iisc.ac.in/cds-students-win-novelty-track-prize-at-the-medgemma-impact-challenge-hosted-by-google-research/ | reference |
| Cornell Health AI Hackathon | 2026-03 | Cornell / Weill Cornell | SpineSight XR | XR imaging + AI measurement | Visual evidence and workflow measurement read as stronger than plain chat. | https://news.weill.cornell.edu/news/2026/03/students-design-ai-powered-health-solutions-at-cornell-health-hackathon | reference |
| Cornell Health AI Hackathon | 2026-03 | Cornell / Weill Cornell | Scrub XR | OR instrument tracking | Medical AI can win through workflow safety, not diagnosis. Atlas should emphasize error reduction and audit. | https://news.weill.cornell.edu/news/2026/03/students-design-ai-powered-health-solutions-at-cornell-health-hackathon | reference |
| WCM-Q MedAI Hack Collaborative | 2025-10 | Weill Cornell Medicine-Qatar / Cornell Tech | Federated Nomads | Federated clinical risk prediction | Privacy and collaboration matter; Atlas should highlight local textbook processing and no patient data. | https://news.cornell.edu/stories/2025/11/first-wcm-q-ai-hackathon-drives-health-care-tech-innovation | reference |
| Harvard HSIL Global Hackathon | 2026-04 | Harvard Health Systems Innovation Lab | Vandy Hack Health | AI case manager for unpaid caregivers | Strong demos translate complex systems into next actions; Atlas can translate concepts into next learning actions. | https://hsph.harvard.edu/news/innovators-apply-ai-solutions-to-health-systems-problems-at-global-hackathon/ | reference |
| Harvard HSIL Global Hackathon | 2026-04 | Harvard Health Systems Innovation Lab | Kidney Connective | Transplant list coordination | Matching/pathway advancement beats generic answers; Atlas can guide question -> chapter -> mechanism -> audit. | https://hsph.harvard.edu/news/innovators-apply-ai-solutions-to-health-systems-problems-at-global-hackathon/ | reference |
| HL7 Global AI Challenge | 2025 | HL7 International | Omni Health Nexus | Standards-based intelligent medical assistant | Structure outputs as evidence objects, not prose only. | https://blog.hl7.org/hl7-international-announces-winners-of-global-ai-challenge-showcasing-standards-based-innovation-in-healthcare | reference |
| HL7 Global AI Challenge | 2025 | HL7 International | Aidbox Forms AI Assistant | FHIR SDC form assistant and analytics | Structured fields and data-quality checks map well to claim audit and graph nodes. | https://blog.hl7.org/hl7-international-announces-winners-of-global-ai-challenge-showcasing-standards-based-innovation-in-healthcare | reference |
| XPC / Canvas Medical Hackathon | 2025-09 | Canvas Medical / XPC | WellBeyond | Discharge intake workflow | Real workflow integration beats a standalone chat box. | https://www.canvasmedical.com/articles/xpc-hackathon-2025 | reference |
| XPC / Canvas Medical Hackathon | 2025-09 | Canvas Medical / XPC | EpiNet | Population health insight generation | Convert scattered inputs into maps/insights; Atlas can convert textbook evidence into a mechanism map. | https://www.canvasmedical.com/articles/xpc-hackathon-2025 | reference |
| Medi-Hack 2025 | 2025-08 | Devpost AI for Medical Innovation | HospitAll | Records, appointment, report analysis, voice notes | Complete product loop matters; Atlas should have stable tabs, not one loose prompt. | https://medi-hacks.devpost.com/project-gallery | reference |
| Medi-Hack 2025 | 2025-08 | Devpost AI for Medical Innovation | EchoWell AI | Voice/text depression risk dashboard | Explainable dashboard pattern is useful; avoid making Atlas a diagnosis tool. | https://devpost.com/software/echowell-ai | reference |
| HealTech Innovators Hackathon | 2025-11 to 2026-01 | LA Hacks / Devpost | SafeMother | Offline maternal danger-sign scoring | Red-flag and rule-bound outputs are compelling; Atlas can use evidence-bound warning labels. | https://health-hackx-27285.devpost.com/project-gallery | reference |
| HealTech Innovators Hackathon | 2025-11 to 2026-01 | LA Hacks / Devpost | MediSync | 3D body map + symptom analysis | A visual entry point makes value visible quickly; Atlas should show graph/map first. | https://health-hackx-27285.devpost.com/project-gallery | reference |
| RSNA AI Challenge | 2025-07 to 2025-11 | RSNA and partners | Top imaging teams and Educational Merit winners | Medical image detection/localization | Educational merit rewards clear, reproducible pipeline; Atlas demo should expose the evidence pipeline. | https://www.rsna.org/news/2025/november/2025-ai-challenge-winners | reference |
| MICCAI UNICORN Lighthouse Challenge | 2025 | MICCAI | UMedPT | Unified foundation model benchmark | Cross-task/cross-modality framing supports Atlas' cross-textbook story. | https://www.rwth-aachen.de/go/id/brftvw?lidx=1#aaaaaaaaabrftyw | reference |
| NIH DEBUT Challenge | 2025-08 | NIH/NIBIB / VentureWell | ShockSense | Pediatric hemorrhagic shock early recognition | Early signal + explainability is strong; Atlas can explain warning mechanisms without giving diagnosis. | https://www.nibib.nih.gov/programs/division-interdisciplinary-training-didt/debut/2025-winners | reference |
| Microsoft RHAIL Challenge | 2026-02 | Microsoft Rural Health AI Lab / ScaleHealth / AHA | Switchboard Health | Rural specialty referral routing | Healthcare winners often complete a task chain. Atlas should complete learning and audit chains. | https://www.switchboardhealth.com/post/switchboard-health-wins-microsoft-rural-health-ai-lab-pitch-competition | reference |

## Chinese And Asian Cases

| Case | Time | Organizer | Work | Shape | MedReason Atlas Takeaway | URL | Adoption |
|---|---:|---|---|---|---|---|---|
| 首届腾讯云黑客松 AI Agent 赛道 | 2025-09 | 腾讯云 / 清华 iCenter 团队参赛 | 智护心言 AuraCalm | 术前心理辅导机器人 | 情绪状态 + 医学解释 + 报告生成的轻闭环可借。 | https://www.icenter.tsinghua.edu.cn/info/1055/2506.htm | reference |
| 全国模拟医学创新大赛 | 2025-09 | 中国医院协会模拟医学专业委员会 | 基于多角色 AI 智能体的临床思维训练系统 | LLM + RAG + 北大教材 + 虚拟患者/教师/考官 | 最接近 Atlas 的中文案例：教材 RAG + 临床思维训练 + 多角色。 | https://scme.bjmu.edu.cn/xwdt/547123108a54414d8dcfbcd78c49b622.htm | core |
| 全国医学教学智能体大赛 | 2026-04 | 北大医学-超星数智教育联合实验室指导 / 超星主办 | 赛道通知 | 医学教与学辅助、临床技能训练、课程智能体 | 验证医学教学智能体赛道存在，且需要全过程教学支持。 | https://portal.smu.edu.cn/ctd/info/1073/37809.htm | core |
| 首届 AI 赋能在线教学创新成果大赛 | 2025-11 | 中国教育技术协会 | 延边大学岐问杏林 MedicNex | 医学智能体、基础-临床整合 | 基础-临床整合可作为 Atlas 叙事核心。 | https://www.ybu.edu.cn/info/1020/7311.htm | core |
| 首届 AI 赋能解剖学应用能力大赛 | 2025-10 | 中国解剖学会等 | 多个解剖学习作品 | 限时 AI 创作解剖学习内容 | 图文导航、层级关系、网状关联可迁移到概念图谱。 | https://hnyxy.hactcm.edu.cn/info/1048/32937.htm | reference |
| 全国 AI 教学创新大赛 | 2025-10 | 中国教育技术协会 | 中医药文化课程 AI 教学智能体 | 个性化学习路径、多模态交互 | 学习路径有价值，但 Atlas 要保持教材证据和审计。 | https://news.gdmu.edu.cn/info/1005/52048.htm | reference |
| 全国智慧医保大赛 | 2025-12 | 国家医保局等 | 178 支获奖队伍 | 医保、大模型、智能体、质控 | 偏政策医保；可借质控和审计，不作为主线。 | https://www.nhsa.gov.cn/art/2025/12/18/art_14_19062.html | reference |
| 新质生产力 AI+医疗创新应用大赛 | 2025-11 | 美年健康、阿里云等 | 多个医疗健康大模型项目 | 专病筛查、真实世界数据、机器人 | 产业赛重真实场景；Atlas 要展示真实教学场景。 | https://finance.sina.cn/stock/jdts/2025-11-03/detail-infwcvci2304605.d.html | reference |
| 兴智杯 AI+医疗赛道 | 2025-12 | 全国人工智能创新应用大赛 | 中山三院人机协同新范式 | 私域 GPT、预问诊、循证知识库 | 私域知识库 + 工作流闭环强相关，但诊疗方向需避开。 | https://www.zssy.com.cn/article/29411 | reference |
| CCF 珠海 AI+医疗赛道 | 2025-12 | CCF 等 | 零幻觉 DIP 病案质控系统 | 病案质控、低幻觉大模型 | “零幻觉/质控”可直接转译为答案审计。 | https://www.cn-healthcare.com/articlewm/20251215/content-1662824.html | reference |
| ModelScope/Datawhale AI Hackathon Tour | 2026-03 | ModelScope / Datawhale | 康药智盒 | OCR + 老年慢病 + 软硬件 | OCR/药品说明书提示图文页码导航价值。 | https://news.seu.edu.cn/2026/0323/c5495a558964/page.htm | reference |
| SGHackitRx 2025 | 2025-08 to 2025-09 | Pharmaceutical Society of Singapore / Cogniss | Care+ | No-code digital health app | 证明可运行低代码 MVP 比宏大平台更适合短赛。 | https://www.cogniss.com/news/cogniss-powers-innovation-at-sghackitrx-2025 | reference |
| ICESCO App-a-Thon for Health | 2025-11 | ICESCO | NeuroSense, DermaScope AI, CardioRisk AI, PharmaSim, BabyHealth AI | eHealth mobile apps | 移动端、患者护理、轻量应用是亚洲/国际赛常见方向。 | https://icesco.org/en/2025/11/28/icesco-honors-winners-of-200-participant-e-health-innovation-hackathon/ | reference |

## Review Notes

- 国内公开材料更多集中在“医疗智能体/临床辅助/健康管理”，较少直接呈现“教材证据链 + 跨书机制图谱 + 答案审计”的组合。
- 这说明 Atlas 的差异化有空间，但也要避免被误解为临床诊断系统。
- 弱来源或媒体稿保留为参考，不作为核心论证基础。

