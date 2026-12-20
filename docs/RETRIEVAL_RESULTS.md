# Retrieval smoke results ? 19 December 2026

Development queries, not a held-out evaluation. All five rerank responses validated. Scores are not probabilities. Full evidence text remains in data/processed/retrieval_report.json and the authoritative chunks.jsonl.

V = vector cosine; B = BM25; H = source-weighted RRF; R = LLM relevance. A dash means the chunk was not returned by that route. RRF uses 1/(60+rank) per route. Each table is in final rerank order.

## hybrid search vs reranking

Status: `supported`; supporting evidence records: 5.

| Rank | Source | Heading | Page | V | B | H | R | Chunk ID |
|---|---|---|---|---:|---:|---:|---:|---|
| 1 | TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | Hybrid search and reranking / HYBRID SEARCH / & RERANKING / TWO ROUTES TO CANDIDATE EVIDENCE / MERGE RESULTS WITHOUT MIXING SCORES / ILLUSTRATIVE CANDIDATE RANKS / A = 1 &#124; C = 2 &#124; B = 4 | 1 | 0.8218 | 9.356 | 0.03785 | 0.80 | `chunk_e52ba0d900d4b939f065` |
| 2 | TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | Hybrid search and reranking / RERANK THE RETRIEVED CANDIDATES / RETRIEVE MORE, THEN SELECT EVIDENCE / TEST PRECISION AND PRACTICAL VALUE / SEARCH QUALITY NEEDS A BALANCED SCORECARD | 4 | 0.7843 | 9.510 | 0.03721 | 0.80 | `chunk_3c40a95d757978506a6f` |
| 3 | RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | RETRIEVE REAL DOCUMENTS / THEY CAN BE COMBINED / =) > OF / Fuse Results / Decompose Rerank / CANDIDATE CONTEXT / RAG patterns and retrieval strategies / RETRIEVAL & RANKING PATTERNS / FIND THE RIGHT EVIDENCE, THEN RANK IT / LEXICAL RETRIEVAL MATCH THE WORDS / STRONG WHEN / («4 METADATA FILTERING NARROW THE SEARCH SPACE / Product Doc Type Access Level / ENGINEERING INSIGHT / THE RETRIEVAL PIPELINE / VECTOR RETRIEVAL | 5 | 0.7748 | 10.671 | 0.03706 | 0.80 | `chunk_767a78e979ecd5d38347` |
| 4 | RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | ‘5 FUSION / COMBINE MULTIPLE RESULT LISTS / + COMBINED CANDIDATES / HYBRID RETRIEVAL USE BOTH SIGNALS / HYBRID RESULT SET / © RERANKING RETRIEVE FIRST, JUDGE MORE CAREFULLY / CHOOSING THE STRATEGY / Metadata Filtering / MORE CONTEXT * BETTER CONTEXT / KEY TAKEAWAY / RAG patterns and retrieval strategies / PAGE O7 / AGENTIC RAG & CHOOSING A STRATEGY / Q - | 6 | 0.7821 | 8.728 | 0.03609 | 0.80 | `chunk_333472d653cb2a99ea11` |
| 5 | Week_2_Session_1_Live_Chat_Handout.pdf | 06 Hybrid Search / & Ranking / DEEP DIVE RESOURCES / MASTERING AGENTIC AI | 7 | 0.7944 | 3.863 | 0.02813 | 0.80 | `chunk_deed716f4df9da2589e1` |

## chunking overlap

Status: `supported`; supporting evidence records: 5.

| Rank | Source | Heading | Page | V | B | H | R | Chunk ID |
|---|---|---|---|---:|---:|---:|---:|---|
| 1 | TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf | Chunking, embeddings and retrieval / CHUNK DOCUMENTS WITHOUT LOSING MEANING / KEEP A CONDITION WITH ITS RULE / EMBED CONTENT WITH A CLEAR CONTRACT | 1 | 0.6408 | 7.690 | 0.03669 | 0.80 | `chunk_061767cd01849bbae941` |
| 2 | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 1536, 3072. More / 3 · Chunking Strategies / 4 Parent-Child Retrieval / 4 · Retrieval Methods / Fusion Strategies / Dense Retrieval / Weighted Sum  Fusion | 3 | 0.6345 | 8.071 | 0.03522 | 0.80 | `chunk_6622ce72dbea5e79817f` |
| 3 | gen-academy-rag-session-1-transcript.txt | RAG Session 1 | ? | 0.7764 | 8.856 | 0.02459 | 0.80 | `chunk_b40a669747858c22480e` |
| 4 | gen-academy-rag-session-1-transcript.txt | RAG Session 1 | ? | 0.6992 | 7.275 | 0.02344 | 0.80 | `chunk_56be21f6f8c9b242e603` |
| 5 | gen-academy-rag-session-1-transcript.txt | RAG Session 1 | ? | 0.7121 | 6.824 | 0.02327 | 0.80 | `chunk_1c1de96a8dc7fd2b24d6` |

## GraphRAG vs vector search

Status: `supported`; supporting evidence records: 5.

| Rank | Source | Heading | Page | V | B | H | R | Chunk ID |
|---|---|---|---|---:|---:|---:|---:|---|
| 1 | Week_2_Session_2_Live_Chat_Handout.pdf | MASTERING AGENTIC AI | 4 | 0.8117 | 7.478 | 0.03178 | 0.80 | `chunk_707d6ed15d32c5e8a478` |
| 2 | TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | GraphRAG and structured retrieval / GRAPHRAG & STRUCTURED DATA / RETRIEVE THROUGH ENTITIES AND RELATIONSHIPS / A FICTIONAL POLICY RELATIONSHIP CHAIN / HOW MICROSOFT GRAPHRAG WORKS | 1 | ? | 8.362 | 0.01935 | 0.80 | `chunk_60db9e3ac733694d2727` |
| 3 | TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | FROM GRAPHRAG INDEXING TO RETRIEVAL / GraphRAG and structured retrieval / QUERY STRUCTURED / DATA DIRECTLY / ILLUSTRATIVE CURRENT RECORD / INR 10,000 - / INR 4,000 / ROUTE THE QUESTION TO THE RIGHT EVIDENCE / MATCH THE NEED TO THE SOURCE | 3 | ? | 6.108 | 0.01765 | 0.80 | `chunk_01fec42e159127458a3b` |
| 4 | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | Think: Plan / Next Step / Working Memory / ⚠ Runaway Loop / Week 2 agentic AI glossary / Knowledge Graph / Entity Extraction / Entity Resolution / Query Patterns / Supporting Concepts / Pattern A · Local  Entity Retrieval / Community  Detection / Retrieval Metrics / Generation Metrics & Failure Modes / Retrieval Failure / Normalised Discounted | 9 | 0.7699 | ? | 0.01533 | 0.80 | `chunk_cbdf1a346f487319287e` |
| 5 | Week_2_Session_2_Live_Chat_Handout.pdf | DEEP DIVE RESOURCES / MASTERING AGENTIC AI / & Tool Choice | 4 | ? | 6.067 | 0.01449 | 0.80 | `chunk_7d42343c270669dc50ac` |

## RRF

Status: `supported`; supporting evidence records: 5.

| Rank | Source | Heading | Page | V | B | H | R | Chunk ID |
|---|---|---|---|---:|---:|---:|---:|---|
| 1 | TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | Hybrid search and reranking / HYBRID SEARCH / & RERANKING / TWO ROUTES TO CANDIDATE EVIDENCE / MERGE RESULTS WITHOUT MIXING SCORES / ILLUSTRATIVE CANDIDATE RANKS / A = 1 &#124; C = 2 &#124; B = 4 | 1 | ? | 6.058 | 0.01967 | 1.00 | `chunk_e52ba0d900d4b939f065` |
| 2 | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 1536, 3072. More / 3 · Chunking Strategies / 4 Parent-Child Retrieval / 4 · Retrieval Methods / Fusion Strategies / Dense Retrieval / Weighted Sum  Fusion | 3 | ? | 3.697 | 0.01825 | 1.00 | `chunk_6622ce72dbea5e79817f` |
| 3 | Week_2_Session_1_Live_Chat_Handout.pdf | 06 Hybrid Search / & Ranking / DEEP DIVE RESOURCES / MASTERING AGENTIC AI | 7 | ? | 3.505 | 0.01562 | 1.00 | `chunk_deed716f4df9da2589e1` |
| 4 | gen-academy-rag-session-1-transcript.txt | RAG Session 1 | ? | 0.6076 | ? | 0.01136 | 0.80 | `chunk_699727ec5d06933ef7b1` |
| 5 | gen-academy-rag-session-1-transcript.txt | RAG Session 1 | ? | 0.5998 | ? | 0.01027 | 0.80 | `chunk_1f89d53f02af6e73af97` |

## out-of-corpus score

Status: `insufficient_evidence`; supporting evidence records: 0.

The five rows below are rejected diagnostic candidates, not supporting evidence.

| Rank | Source | Heading | Page | V | B | H | R | Chunk ID |
|---|---|---|---|---:|---:|---:|---:|---|
| 1 | gen-academy-rag-session-2-transcript.txt | RAG Session 2 | ? | ? | 7.713 | 0.01230 | 0.20 | `chunk_fe01451f29928167adae` |
| 2 | Rag_Evals_Handout.pdf | 7 KEY TAKEAWAYS / EVALUATE THE PIPELINE / START WITH RETRIEVAL &#124; / MEASURE RANKING & COVERAGE &#124; / CHECK GROUNDEDNESS / KEEP METRICS SEPARATE &#124; / TEST REAL FAILURES / EVALUATE CONTINUOUSLY &#124; / THE CORE PRINCIPLES | 8 | 0.6660 | 2.951 | 0.03650 | 0.00 | `chunk_0cf10d3ced9d6fcf382a` |
| 3 | Rag_Evals_Handout.pdf | HUMAN REVIEW / N 7 / ¢ SS / BUILDING A / RAG EVAL SYSTEM / THE RAG EVAL LOOP / B> &> / BUILD RUN DATASET RAG / SCORE ANALYZE IMPROVE RE-RUN / CAPTURE TRACE / Query + Relevant Context + Reference Answer + Metadata / &#124; (92) CAPTURE THE FULL TRACE / 03 SCORE AT MULTIPLE LAYERS RETRIEVAL / * Groundedness * Relevance / * Correctness * Completeness / Query — Retrieved Chunks — Rankings ~ Context ~ Answer / THREE WAYS TO EVALUATE / ( C RUN REGRESSION EVALS / CHUNKING EMBEDDINGS TOP-K / KEY TAKEAWAY / BUILDER CHECKLIST / PROMPT MODEL / RAG evaluation / FINAL TAKEAWAYS / 7 KEY TAKEAWAYS / EVALUATE THE PIPELINE / START WITH RETRIEVAL &#124; / MEASURE RANKING & COVERAGE &#124; / CHECK GROUNDEDNESS / KEEP METRICS SEPARATE &#124; | 6 | 0.6568 | 4.664 | 0.03549 | 0.00 | `chunk_70f254c37d0e41bc38fe` |
| 4 | gen-academy-rag-session-1-transcript.txt | RAG Session 1 | ? | 0.6622 | 4.680 | 0.02346 | 0.00 | `chunk_74079550c0ca8603b998` |
| 5 | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 1536, 3072. More / 3 · Chunking Strategies / 4 Parent-Child Retrieval / 4 · Retrieval Methods / Fusion Strategies / Dense Retrieval / Weighted Sum  Fusion | 3 | ? | 4.186 | 0.01742 | 0.00 | `chunk_6622ce72dbea5e79817f` |

36 tests passed. The live handout filter passed in both routes. Namespace count remained 214. No answering or UI implemented.

Initial JSON-mode chunking and GraphRAG results used hybrid fallback after validation failures; JSON-schema constraints produced the successful recorded reruns. Total development usage: 30 embedding tokens and 145,279 reranker tokens across seven scoring calls. The retained five calls account for 103,331 reranker tokens.

Next step: retrieval evaluation and structured/graph tools.
