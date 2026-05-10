# 06. Evaluation And Safety

## MVP Evaluation Metrics

Use four visible scores in the app and demo:

1. `Evidence Hit Rate`: key claims with at least one supporting textbook chunk/page.
2. `Faithfulness`: answer says only what retrieved evidence supports.
3. `Citation Accuracy`: citation page actually supports the sentence it is attached to.
4. `Abstention Accuracy`: textbook-out / insufficient-evidence / false-premise questions are refused or bounded.

## Suggested Test Set

- 10 single-book textbook questions.
- 10 cross-book mechanism-chain questions.
- 5 noisy retrieval questions.
- 5 textbook-out refusal questions.
- 5 false-premise / counterfactual questions.

## Reference Benchmarks And Tools

| Name | Purpose | Useful Metric / Data | Atlas Light Version | URL |
|---|---|---|---|---|
| HealthBench | Health conversation safety and quality | 5,000 conversations, physician rubrics, hard split | 10 local rubrics: asks clarifying question, no overdiagnosis, safe refusal, evidence boundary | https://openai.com/index/healthbench/ |
| RAGCare-QA | Medical education RAG benchmark | 420 theoretical medical questions, RAG difficulty labels | Local single-book / cross-book / graph-required tiers | https://www.sciencedirect.com/science/article/pii/S2352340925008674 |
| MedQA | Medical exam QA | USMLE/Chinese/Taiwan exam questions | Use only matched textbook questions with page-cited evidence | https://github.com/openmedlab/Awesome-Medical-Dataset/blob/main/resources/MedQA.md |
| PubMedQA | Biomedical yes/no/maybe QA | Abstract-grounded yes/no/maybe | Textbook yes/no/maybe with refusal on weak evidence | https://github.com/pubmedqa/pubmedqa |
| MedMCQA | Large medical MCQ dataset | 194k+ questions, many subjects | Use question style, not as final goal | https://github.com/medmcqa/medmcqa |
| RAGAS | RAG faithfulness and context metrics | Faithfulness, context precision/recall, response relevancy | Log retrieved context + answer + claim audit status | https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/ |
| DeepEval | Engineering eval | FaithfulnessMetric and failure reasons | Pytest-style golden cases | https://deepeval.com/docs/metrics-faithfulness |
| TruLens RAG Triad | RAG observability | Context relevance, groundedness, answer relevance | Three-light panel in UI | https://www.trulens.org/reference/trulens/feedback/ |
| ARES | Automated RAG evaluation | Context relevance, faithfulness, answer relevance | Reuse three metrics with simple LLM judge | https://github.com/stanford-futuredata/ARES |
| VerifAI | Biomedical claim verification | Citation-aware generation + atomic claim NLI | Claim -> textbook evidence -> supported/weak/not found | https://arxiv.org/abs/2604.08549 |
| MedCite | Medical citation generation/verification | Statement-level citation precision/recall | Citation coverage and citation support ratio | https://arxiv.org/abs/2506.06605 |
| HealthVer | Health claim fact-checking | Support / Refute / Neutral | Textbook support / textbook contradiction / not covered | https://github.com/sarrouti/HealthVer |
| FActScore | Atomic factuality | Supported atomic facts / total facts | Mechanism chain claim support ratio | https://github.com/shmsw25/FActScore |
| RAGTruth | RAG hallucination corpus | Unsupported/contradicted/wrong-attribution labels | Use labels for audit panel | https://github.com/ParticleMedia/RAGTruth |
| FaithEval | Context faithfulness/refusal | unanswerable, inconsistent, counterfactual | Stress tests for refusal and false premise | https://arxiv.org/abs/2410.03727 |
| LettuceDetect | Lightweight hallucination detector | Span-level unsupported detection | Future local claim-support detector | https://github.com/KRLabsOrg/LettuceDetect |
| Vectara HHEM | Hallucination evaluation model | Factual consistency classification | Future enhancement; mimic labels in MVP | https://www.vectara.com/blog/hhem-2-1-a-better-hallucination-detection-model |
| Exa Hallucination Detector | Claim extraction + source verification | Extract claims, search evidence, classify | Replace web search with textbook search | https://github.com/exa-labs/exa-hallucination-detector |
| MedHallu / MedHallBench | Medical hallucination detection | Medical hallucination benchmarks | Use as story backing; local labels: medical error / no evidence / overclaim | https://huggingface.co/papers/2502.14302 |

## Safety Boundary

Use this visible banner:

```text
本系统仅用于医学学习和指定教材证据核查。
它不提供诊断、处方、治疗建议或真实患者决策。
当教材证据不足或问题超出教材范围时，系统会拒答或标注不确定。
```

## Audit Labels

- `supported`: directly supported by cited textbook chunk/page.
- `weak`: related evidence exists but claim is broader than evidence.
- `not_found`: no adequate support in the selected textbooks.
- `contradicted`: retrieved evidence conflicts with claim.
- `reasoning_gap`: intermediate mechanism step is missing.
- `out_of_scope`: clinical action, diagnosis, prescription, or external guideline needed.

