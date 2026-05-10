# 02. Products And Market References

## Market Map

同类和邻域产品可分为六类：

1. Clinical evidence search / CDS: OpenEvidence, ClinicalKey AI, UpToDate Expert AI, DoxGPT, Glass Health.
2. Medical education tutor: Osmosis AI, AMBOSS Learn, Lecturio, ScholarRx, MedStudy, QWorld.
3. Exam / QBank support: UWorld, Lecturio, Quizlet AI, MedStudy.
4. Patient education / triage: Ada, Infermedica, Healthily Dot, Ubie, MedlinePlus, Merck Manual, Mayo.
5. Document/research workspace: NotebookLM, Elicit, Consensus, Scite, SciSpace, Perplexity.
6. Answer audit / hallucination detection: VerifAI, Patronus, TraceBench, Exa hallucination detector, generic grading tools.

如果官方命题匹配教材理解/证据审计方向，MedReason Atlas 候选壳的可赢位置不是其中任何单点，而是：

**教材内证据导航 + 机制链 + 跨教材概念图谱 + 答案审计 + 安全拒答。**

## Core Product References

| Product | Users | Core Interaction | Borrow For Atlas | Limit | URL |
|---|---|---|---|---|---|
| ClinicalKey AI | Clinicians / institutions | Natural-language clinical Q&A with citations and citation validation | Claim-level citation checking; source trace UI | Clinical decision support, not education-first | https://www.elsevier.com/products/clinicalkey/clinicalkey-ai |
| Osmosis AI | Medical students / teachers | Explanations, teaching content, quizzes from Elsevier medical content | Closest textbook tutor analogue; page-cited learning support | Less emphasis on cross-book graph and audit | https://www.osmosis.org/features/osmosis-ai |
| AMBOSS AI Mode | Students / clinicians | Knowledge-base grounded questions, study recommendations | Mode switching, next-step learning recommendations, AI content labeling | Closed editorial corpus | https://support.amboss.com/hc/en-us/articles/43601233276689-AI-Mode-Learnings-FAQs |
| Lecturio AI Tutor | Medical exam learners | QBank-embedded reasoning help | Embed tutoring inside concrete task, not separate chat | Exam-prep oriented | https://www.lecturio.com/medical/ai-tutor/ |
| ScholarRx TAI / Bricks | Faculty / learners | AI-generated structured teaching modules | Convert textbook chunks into structured learning objects | Authoring-focused, not live evidence audit | https://docs.scholarrx.com/docs/beta-feature-docs/bricks-create/create-bricks-with-tai |
| MedStudy | Medical students | Upload lectures/textbooks, generate MCQs/flashcards/cases/tutor | Good upload-to-learning-object pattern | Easy to become generic quiz tool | https://www.medstudy.space/ |
| QWorld.AI | USMLE learners | AI chat, PubMed citations, images, mnemonics | Citation-backed study explanations | Exam-only gravity | https://www.qworld.ai/ |
| iatroX | Medical learners / clinicians | Clinical assistant plus QBank, guideline-grounded | Walled-garden evidence design | Guideline-dependent, less textbook mechanism | https://www.iatrox.com/ |
| MEDWISE | Chinese medical learners / clinicians | Chinese medical Q&A, 25+ disciplines, image/text input | Chinese medical knowledge product baseline | Public architecture unclear | https://medwise.org.cn/ |
| MedicNex / 岐问杏林 | Medical education | LLM + medical knowledge base education assistant | Domestic medical education intelligence reference | Public technical detail limited | https://www.medicnex.com/ |
| OpenEvidence | Verified clinicians | Literature-backed medical answers and deep consult | Fast answer + deep research dual mode | Doctor-facing; do not copy clinical positioning | https://www.openevidence.com/ |
| Doximity GPT / DoxGPT | Clinicians | Clinical Q&A, documentation, patient instructions, citations | Workflow embedding and citations | Physician network product | https://blog.doximity.com/articles/doximity-gpt-faster-full-sources-and-peer-reviewed |
| UpToDate Expert AI | Clinicians | Conversational answers over expert UpToDate content | Expert-curated source boundary | Closed, subscription, CDS | https://www.wolterskluwer.com/en/solutions/uptodate/ai-clinical-decision-support |
| Glass Health | Clinicians / developers | Differential diagnosis, plans, citations, API | Evidence-backed medical agent API pattern | Clinical use risk | https://glass.health/developer-api |
| Ailva | HCPs | Citation pre-verification, literature reasoning | Verify citation before display | NPI/clinical positioning | https://ailva.ai/ |
| Vera Health | Clinicians | Medical literature/guideline search with inline citations | Search-first, evidence-grade-first answer | Education UI weak | https://www.verahealth.ai/ |
| VisualDx | Clinicians / students | Diagnostic image library and differential support | Visual and diverse image navigation patterns | Visual diagnosis; do not imitate diagnosis claims | https://www.visualdx.com/ |
| Ada / Infermedica / Healthily / Ubie | Patients / health systems | Symptom checker, triage, patient flow | Risk-boundary and structured question flow | Regulated patient-facing triage; avoid as Atlas mainline | https://about.ada.com/patient-finding/ |

## Research And Learning Workspace References

| Product | Core Interaction | Borrow For Atlas | Limit | URL |
|---|---|---|---|---|
| NotebookLM | Select sources, chat, generate guides/audio/tables | Source-first workspace, selected-textbook grounding | Source-level citations are not enough for claim audit | https://support.google.com/notebooklm/answer/16215270?co=GENIE.Platform%3DDesktop&hl=en |
| Perplexity | Answer with citations and source selector; Spaces for files | Source selector: textbooks / papers / notes | Web citations not medical-grade by default | https://www.perplexity.ai/help-center/en/articles/10354975-getting-started-with-perplexity |
| Elicit | Literature screening, extracted fields, supporting quotes | Claim/field/source table for answer audit | Systematic-review oriented | https://elicit.com/solutions/literature-review |
| Consensus | Study snapshots and consensus meter | Evidence direction labels: supports / not enough / conflicts | Paper evidence, not textbook concept learning | https://help.consensus.app/en/articles/9922673-how-consensus-works |
| Scite | Smart citations: supporting, mentioning, contrasting | Audit labels for claims | Needs citation network; textbooks lack this naturally | https://scite.ai/ |
| SciSpace | Highlight PDF content and ask questions | Click paragraph/table/figure and ask for explanation | Paper-reader oriented, not cross-book graph | https://ojs.aaai.org/index.php/AAAI/article/view/30578 |
| Khanmigo | Socratic tutor and teacher tools | Ask before answer; nudge mechanism reasoning | Not medical-source grounded | https://khanmigo.ai |
| Quizlet AI | Notes to flashcards, tests, outlines | Generate concept cards and misconceptions from chunks | Must bind cards to page citations | https://quizlet.com/blog/ai-study-era |
| CortexOS / Lightmap / WiseGraph | PDF/notes to knowledge graph and learning cards | Concept graph as primary UI | Usually weak on medical reliability | https://www.swiftintellect.com/cortexos |
| LearningClues / Coursera Coach | Course-material assistant | Course-internal assistant framing | LMS-dependent | https://learningclues.com/ |
| Gradulo / Ray AI / StackGrader | AI answer grading and feedback | Medical answer audit UX | Generic grading lacks evidence-grade medical checks | https://gradulo.com/check-my-work |

## Product Design Decisions For Atlas

- Main screen: source-first workspace, not landing page.
- Answer format: mechanism path + claim-level evidence + concept graph.
- Default audience: medical learning and evidence navigation, not patient diagnosis.
- Auxiliary tabs: quiz, flashcards, plain-language summary.
- Main differentiator: audit mode. A generic medical tutor can answer; Atlas should verify and repair answers against the provided textbooks.
