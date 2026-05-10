# 08. Review Notes And Gaps

## Direction Review

After two rounds of parallel research, no source category contradicted the usefulness of MedReason Atlas-style components for a textbook-grounded prompt. This does not decide the submission before the official prompt.

The strongest convergence:

- Hackathon winners: workflow-specific, evidence-visible, safety-aware demos win.
- Products: clinical and education tools already do Q&A; fewer offer textbook-specific claim audit and cross-book maps.
- Technical architectures: robust retrieval + citations + audit beats framework-heavy stack.
- Medical education research: concept maps, virtual patients, and mechanism reasoning are established learning patterns.
- Evaluation: faithfulness, citation accuracy, and abstention are the right differentiators.

## Priority Ranking

If the official prompt fits textbook-grounded reasoning/audit, priority ranking:

1. Core:
   - claim audit
   - citation evidence cards
   - mechanism chain
   - cross-textbook concept graph
   - safe refusal / textbook-in-out classifier
2. Strong secondary:
   - page/figure/table navigation
   - learning path recommendation
   - student answer repair
   - misconception radar
3. Auxiliary:
   - quiz generation
   - flashcards
   - plain-language summary
4. Avoid as mainline:
   - AI doctor
   - diagnosis/triage/prescription
   - heavy GraphRAG/RAGFlow deployment
   - generic chat wrapper
   - pure exam prep without evidence audit

## Coverage Boundaries

The knowledge base is broad but not literally exhaustive. Remaining likely gaps:

- Discord/X/LinkedIn-only hackathon announcements.
- Internal hospital hackathons without public project pages.
- DoraHacks and MLH small campus events with incomplete archives.
- Kaggle writeups hidden behind platform UI or requiring login.
- Chinese media pages that changed or are blocked after crawl time.
- Products with private beta or no public architecture documentation.

## Source Reliability Review

Core recommendations are anchored in high-reliability sources:

- official challenge pages
- university/hospital news
- government or standards organizations
- GitHub repositories
- official product documentation
- arXiv / peer-reviewed papers

Medium-reliability sources are retained only as market scan evidence:

- industry media
- project marketing pages
- reposts of official news

Low-reliability sources should not be used as primary evidence for product decisions.

## Direction Adjustments Made

- Added Chinese/Asia scan after first round identified likely gap.
- Added judging/demo scan because the contest is short and likely demo-first.
- Added evaluation/safety scan because medical hallucination and citation errors are central differentiators.
- Added 5-hour implementation stack after architecture scan showed full frameworks are too heavy.
- Added adjacent product scan to avoid missing NotebookLM/Elicit/Scite-style evidence workspace patterns.
- Added explicit decision boundary after user correction: do not decide the work before the prompt is released.

## Next Suggested Work

1. Wait for the official prompt and route the product shape from the actual requirements.
2. If the prompt fits, build an `Atlas MVP skeleton` with:
   - SQLite FTS5 index
   - search endpoint
   - evidence-card UI
   - mechanism-chain prompt
   - claim-audit prompt
   - Mermaid graph output
3. Prepare 35 local eval questions only if the prompt involves textbook QA/RAG/audit:
   - 10 single-book
   - 10 cross-book
   - 5 noise
   - 5 textbook-out
   - 5 false premise
4. Prepare demo examples only as optional readiness material:
   - 炎症导致发热
   - 肺炎导致缺氧
   - 休克与多器官功能障碍
   - 错误学生答案审计
5. Keep all textbook PDFs and extracted chunks out of public GitHub unless organizers explicitly allow redistribution.
