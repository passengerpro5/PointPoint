# 03. Technical Architecture References

## Architecture Conclusion

Do not install a heavyweight RAG framework during a 5-hour contest unless the live prompt explicitly requires it.

Recommended architecture:

```text
7 textbook PDFs / chunks
  -> SQLite FTS5 BM25
  -> optional embedding retrieval
  -> RRF fusion
  -> optional reranker or LLM relevance grader
  -> grounded answer
  -> claim audit
  -> citation/evidence cards
  -> mechanism chain / concept graph / page navigation
```

## Reference Projects

| Project | Category | Architecture | Borrow | 5-Hour Version | URL | Adoption |
|---|---|---|---|---|---|---|
| RAG-Anything | Multimodal document RAG | Parser bus + text/image/table/formula processors + LightRAG/KG | Typed document elements | Copy schema only: `type,page,caption,source_span` | https://github.com/HKUDS/RAG-Anything | reference |
| LightRAG | Lightweight GraphRAG | Entity-relation extraction + graph/text dual retrieval | Concept nodes and relation edges | Handwrite lightweight KG for 20-50 key concepts | https://github.com/HKUDS/LightRAG | reference |
| RAGFlow | Enterprise PDF RAG | DeepDoc, template chunking, fused rerank, citations | Evidence-card UI and chunk trace | Borrow UX, not Docker stack | https://github.com/infiniflow/ragflow | reference |
| Docling | Document parsing | Layout, reading order, table, formula, image classification | Upgrade parser for tables/figures | Use only if pypdf text is insufficient | https://docling-project.github.io/docling/ | reference |
| MinerU | PDF/OCR parsing | PDF/images/Office to Markdown/JSON with OCR/VLM | Scanned PDF and visual parsing | Use only if prompt asks complex layout/scan | https://github.com/opendatalab/MinerU | reference |
| Marker | PDF to Markdown/JSON | Converts PDFs/images/Office to markdown/json/chunks | Fast fallback parser | Use to re-extract one problematic book | https://github.com/datalab-to/marker | reference |
| Unstructured | Document ETL | `partition_pdf`, hi_res/table inference, elements | Table extraction ideas | Too heavy for default MVP | https://github.com/Unstructured-IO/unstructured | reference |
| ColPali | Visual document retrieval | Page rendering + VLM late-interaction retrieval | Page-level visual retrieval | Imitate with page preview + text page retrieval | https://github.com/illuin-tech/colpali | reference |
| Qdrant Hybrid Search | Vector/sparse search | Dense + sparse prefetch, RRF/DBSF, reranking | Hybrid retrieval pattern | Implement BM25 + embedding + RRF locally | https://qdrant.tech/documentation/tutorials-search-engineering/reranking-hybrid-search/ | reference |
| LangGraph | Agentic RAG control flow | Retrieve, grade, rewrite, generate, audit conditional graph | Query rewrite and audit loop | Use plain functions unless flow becomes complex | https://docs.langchain.com/oss/python/langgraph/agentic-rag | reference |
| LlamaIndex | Document agents | Query-engine tools, multi-document agents, citation query engine | One textbook = one retrieval tool | Useful if framework is already installed | https://docs.llamaindex.ai/ | reference |
| Haystack | Pipeline RAG | Ingestion/query DAG, branches, loops | Separate ingestion and query pipelines | Borrow structure; no need to install | https://docs.haystack.deepset.ai/docs/pipelines | reference |
| Ragas | RAG eval | Faithfulness, context precision/recall, claim-style evaluation | Claim audit metrics | Light version: claim -> evidence -> status | https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/ | core |
| DeepEval | RAG/LLM tests | Faithfulness, hallucination, relevance metrics | Test naming and failure reasons | Light pytest-style golden cases | https://deepeval.com/docs/metrics-faithfulness | reference |
| DSPy | Prompt/program optimization | Declarative RAG modules and optimizers | Small regression set and prompt tuning | Use 10 fixed textbook questions | https://github.com/stanfordnlp/dspy | reference |
| Microsoft GraphRAG | GraphRAG | KG + community reports + local/global search | Global topic summaries | Do local concept graph only | https://microsoft.github.io/graphrag/query/overview/ | reference |
| OpenSPG KAG | Knowledge graph QA | Logical-form guided reasoning + KG | Specialist fact QA schema | Borrow entity/relation/logical form schema | https://github.com/OpenSPG/KAG | reference |
| Neo4j GraphRAG | Graph + vector/fulltext | Vector/fulltext/graph traversal/text2Cypher | Graph retrieval modes | Use in-memory graph JSON instead | https://neo4j.com/docs/neo4j-graphrag-python/current/index.html | reference |
| PaperQA2 | Citation-grounded scientific QA | RAG over scientific docs with citations | Scientific answer style | Paragraph-level cited answer template | https://github.com/Future-House/paper-qa | reference |
| MedRAG Toolkit | Medical RAG benchmark/toolkit | Medical QA corpus/retriever/LLM eval | Medical RAG evaluation mindset | Prepare textbook-grounded QA set | https://github.com/gzxiong/MedRAG | reference |
| MedGraphRAG | Medical GraphRAG paper | Hybrid chunking + three-level medical entity graph | Evidence-bound medical graph | Three layers: concept / mechanism / textbook evidence | https://huggingface.co/papers/2408.04187 | core |

## Atlas-Specific Architecture Pattern

```mermaid
flowchart TD
  A["User question or student answer"] --> B["Classify mode: QA / mechanism / audit / graph / figure"]
  B --> C["Plan textbook subqueries"]
  C --> D["BM25 or hybrid retrieve"]
  D --> E["Rerank or LLM relevance grade"]
  E --> F{"Enough textbook evidence?"}
  F -- "No" --> G["Refuse or ask for clarification"]
  F -- "Yes" --> H["Generate evidence-grounded output"]
  H --> I["Extract atomic claims"]
  I --> J["Verify each claim against evidence"]
  J --> K["Answer + mechanism graph + evidence cards + audit status"]
```

## Do Not Overbuild

- Do not run RAGFlow/GraphRAG/RAG-Anything full stack onsite unless preinstalled.
- Do not build a full automatic knowledge graph of 7 books during contest time.
- Do not promise visual diagnosis; page/figure navigation is enough unless prompted.
- Do not make LangGraph mandatory for a fixed flow; plain Python functions are faster.

