# 04. Medical Education And Reasoning References

## Why This Matters

The 7 textbooks are not just a question bank. They are a computable medical knowledge space. Winning product value likely comes from making that space navigable, auditable, and teachable.

## High-Value Cases

| Name | Source / Year | Scenario | Core Ability | Atlas Takeaway | URL |
|---|---:|---|---|---|---|
| AI + Knowledge Graph Pathology Tutor | BMC Medical Education, 2026 | Pathology teaching | AI tutor + pathology KG; RCT reports higher achievement | Pathology mechanism graph + weak-point review + case feedback | https://link.springer.com/article/10.1186/s12909-026-09348-8 |
| MedReason | arXiv, 2025 | Medical reasoning paths | Uses medical KG to turn QA into logical thinking paths | Mechanism-chain mode: concept -> evidence path -> answer | https://arxiv.org/abs/2504.00993 |
| MedTutor | arXiv, 2026 | Resident/case learning | Generates teaching content and MCQs from case reports with local docs + PubMed/Semantic Scholar retrieval | Upload/choose case or textbook span -> learning card -> evidence | https://arxiv.org/abs/2601.06979 |
| Clinical Reasoning Tool for Virtual Patients | JMIR Med Educ, 2017 | Virtual patient reasoning | Students build illness-script concept maps aligned to MeSH/expert graphs | Student graph vs expert graph delta view | https://mededu.jmir.org/2017/2/e21 |
| AIteach | BMC Med Inform Decis Mak, 2022 | Virtual cases from real records | NLP extracts cases; interactive history/exam/tests; evaluation report | Case-simulation mode for mechanism learning, not diagnosis advice | https://link.springer.com/article/10.1186/s12911-022-01797-7 |
| AMG-RAG | GitHub/arXiv, 2025 | Medical GraphRAG | Medical KG construction/update with evidence and reasoning | Entity extraction -> relation score -> evidence retrieval -> reasoning | https://github.com/MrRezaeiUofT/AMG-RAG |
| KGARevion | arXiv/ICLR, 2024-2025 | Complex medical QA | LLM generates triples, KG verifies and filters errors | Audit every reasoning statement against graph edges/evidence | https://huggingface.co/papers/2410.04660 |
| KG-Rank | arXiv, 2024 | Long medical QA | KG triples retrieval and ranking | Rank by relations, not just paragraph relevance | https://huggingface.co/papers/2403.05881 |
| RAGCare-QA | Data in Brief, 2025 | Medical education RAG benchmark | 420 theoretical medical questions; GraphRAG difficulty labels | Create local eval tiers: single-book / cross-book / graph-required | https://www.sciencedirect.com/science/article/pii/S2352340925008674 |
| DeepTutor | HKU, 2025-2026 | Document learning assistant | RAG + KG + precise citations + exercise generation | Knowledge base + graph + cited answers + exercises as full product shape | https://hkuds.github.io/DeepTutor/ |
| CortexOS | Swift Intellect, 2026 | PDF to learning graph | PDF -> concept graph/cards/course cards/tutor | Show 7 textbooks as cross-book learning graph | https://www.swiftintellect.com/cortexos |
| Rohy | Open-source virtual patient, 2026 | Emergency/virtual patient simulation | Real-time vital signs, multi-role dialogue, tests | Use simulated teaching cases where actions reveal mechanism gaps | https://saqr.me/rohy/ |
| AIPatient | arXiv, 2024/2025 | EHR-driven simulated patient | KG + Reasoning RAG + six agent types | One disease mechanism graph can drive a virtual patient | https://arxiv.org/abs/2409.18924 |
| MedAgentSim | arXiv/MICCAI, 2025 | Multi-agent clinical interaction | Doctor/patient/measurement agents | Teaching mode can let student choose what to inspect next | https://arxiv.org/abs/2503.22678 |
| MedSimAI | arXiv/LAK, 2025-2026 | OSCE/history training | Standardized patient dialogue + structured feedback | Immediate feedback panel: missing items, organization, reasoning | https://arxiv.org/abs/2503.05793 |
| Aquifer | Medical education product | Virtual case curriculum | Faculty-built cases emphasizing clinical reasoning | Atlas can bridge basic textbooks to case reasoning | https://aquifer.org/ |
| Anatomy.app | Anatomy product | 3D anatomy + AI assistant + quizzes | Jump from concept answer to structure/image | Useful for anatomy/embryology/section navigation | https://anatomy.app/ |
| VOKA 3D Anatomy & Pathology | 3D education product | 3D anatomy and pathology atlas | Normal structure -> lesion structure -> mechanism explanation | Product inspiration for visual mechanism shifts | https://voka.io/product/ |
| SciMynd | 3D / knowledge / workflow product | 3D viewer + AI chat + visual workflow editor | Teacher builds topic modules from entities/docs | Good inspiration for graph-workflow UI | https://scimynd.ai/ |
| PathChat | arXiv, 2023 | Pathology image assistant | Pathology image + text multimodal QA | Future add-on for pathology/embryology image explanation | https://arxiv.org/abs/2312.07814 |
| OpenLabyrinth / OLab | Open-source | Virtual patient authoring/player | Teacher-authored virtual case paths | Low-code case pathway model | https://github.com/olab/Open-Labyrinth |

## Product Interactions To Borrow

- Cross-textbook mechanism chain:
  `normal structure -> normal function -> pathology -> pathophysiology -> manifestation -> textbook evidence`.
- Concept graph panel:
  left evidence cards, center graph, right explanation.
- Answer audit mode:
  claim status = supported / weak / not found / contradicted / reasoning gap.
- Case reasoning mode:
  teaching case only; student chooses next mechanism/question/evidence to inspect.
- Figure/table navigation:
  page, caption, figure/table keywords first; VLM later.

