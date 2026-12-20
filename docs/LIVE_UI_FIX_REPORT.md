# Live UI repair report

## Findings and limits

- Latest vector DB/RRF/GraphRAG traces have the old schema: no rewrite, retrieval snapshots or generation diagnostics. Current source includes these fields; the earlier running backend was stale relative to the workspace. The backend cache now invalidates by source revision and reloads dependent modules before constructing the agent.
- Vector DB and RRF passed evidence coverage, then recorded generation_failed:ValueError. Earlier detailed vector DB runs also captured invalid_inline_citation_syntax. The latest old traces do not preserve the exact validation exception message.
- GraphRAG passed coverage twice, but generated answers failed the grounding audit; the final reranker failed and returned null rerank scores. This was not proof the corpus lacked GraphRAG evidence. Grounding failures now feed safe repair feedback, simple concept generation requests a cited source excerpt, and failed ranking/coverage services have a distinct clean-withholding message.
- Replaying the actual saved vector DB and RRF results under the current code produced no app exception (docs/live-ui-reproduction.log). The original redacted UI exception was not reproducible and no matching live terminal traceback was available in workspace logs. An asynchronous request for that original log remains outstanding; no crash cause is claimed beyond the recorded evidence.
- A fresh Streamlit browser attempt logged a real ProviderError/PermissionError at api.pinecone.io during index readiness lookup (docs/ui-fix-runtime-errors.log). This environment cannot complete new provider-backed answers. The eight-question tests use the real corpus with controlled provider responses; they are not fresh live-answer certification.
- Browser testing found the backend warning hidden inside a collapsed status panel. The clean warning now renders outside that panel. Refused/null legacy results are normalized before rendering all tabs. No CSS, design, avatar or colour values changed.

## Verification

- Full suite count and result: see docs/test-results.log. Eight questions checked in both successful LLM and fallback modes: vector DB, RRF, GraphRAG, chunking, embeddings, hybrid/reranking comparison, context window answered with selected citations; out-of-corpus refused without generation.
- Added backend cache invalidation, explicit synonym expansions, direct-definition eligibility and null-refusal rendering regressions. Semantic coverage and final grounding remain mandatory; all agent retries stay bounded at two.

## Recorded top-five candidates

These scores are from the latest stored live traces, before this repair. They are not new live results. Source/page labels missing from those legacy snapshots are explicitly resolved from the current local corpus by the captured chunk ID. No current-corpus metadata is injected into historical replay. Null scores mean uncaptured or unavailable. JSON preserves full numeric precision: live_ui_recorded_top5.json.

### what is vector DB?

Recorded: 2026-12-20 16:35:58; final attempt 0; rerank status success.

| Chunk ID | Source (local ID lookup) | Page | Vector | BM25 | Hybrid | Rerank |
|---|---|---:|---:|---:|---:|---:|
| chunk_07f50c1c8f42d65e7ab7 | TGA-RAG-Handout-03-Vector-Databases (1).pdf | 1 | 0.738213 | 2.32408 | 0.0355711 | 0.8 |
| chunk_d017d5c947a5a42338be | gen-academy-rag-session-1-transcript.txt | missing | 0.755385 | 2.25595 | 0.0221635 | 0.8 |
| chunk_2e3fd93cc021b2c11a69 | ai_agent_memory_handout_v2.pdf | 5 | missing | 4.62407 | 0.0179104 | 0.8 |
| chunk_aa6a1d3d1481ca0150c3 | ai_agent_memory_handout_v2.pdf | 4 | missing | 4.16689 | 0.0169014 | 0.8 |
| chunk_5729b69473224ecb21de | gen-academy-rag-session-1-transcript.txt | missing | 0.707138 | 4.91305 | 0.0225679 | 0.5 |

### What is RRF?

Recorded: 2026-12-20 16:40:15; final attempt 2; rerank status success.

| Chunk ID | Source (local ID lookup) | Page | Vector | BM25 | Hybrid | Rerank |
|---|---|---:|---:|---:|---:|---:|
| chunk_e52ba0d900d4b939f065 | TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | 1 | 0.829327 | 22.0495 | 0.0384221 | 0.8 |
| chunk_deed716f4df9da2589e1 | Week_2_Session_1_Live_Chat_Handout.pdf | 7 | 0.80569 | 19.5435 | 0.0315136 | 0.8 |
| chunk_6622ce72dbea5e79817f | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 3 | missing | 16.9277 | 0.0188525 | 0.8 |
| chunk_663e3ea0b4b96fff6e14 | Week_2_Office_Hours_Handout.pdf | 1 | missing | 9.93383 | 0.0173913 | 0.8 |
| chunk_3c40a95d757978506a6f | TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | 4 | missing | 6.86124 | 0.016 | 0.8 |

### What is GraphRAG?

Recorded: 2026-12-20 16:38:49; final attempt 2; rerank status fallback.

| Chunk ID | Source (local ID lookup) | Page | Vector | BM25 | Hybrid | Rerank |
|---|---|---:|---:|---:|---:|---:|
| chunk_60db9e3ac733694d2727 | TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | 1 | 0.87519 | missing | 0.0196721 | missing |
| chunk_01fec42e159127458a3b | TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | 3 | 0.839173 | missing | 0.0193548 | missing |
| chunk_cbdf1a346f487319287e | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 9 | 0.868919 | 14.7555 | 0.0188525 | missing |
| chunk_1e0df74111162c280884 | Vectorless_vs_Vector_Retrieval_Handout.pdf | 3 | missing | missing | 0.01875 | missing |
| chunk_f926b558b775831534d7 | Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 5 | 0.836504 | 3.13375 | 0.0185484 | missing |

Next step: run `python -m scripts.live_ui_matrix` in the network-enabled terminal to capture fresh rewrite/score/answer results for all eight questions.


## Current cleanup verification

- Full suite: **105 tests passed** after the general-refusal cleanup, source quarantine and sparse-model expansion tests.
- Production refusal/rewrite logic contains no named unsupported-topic keyword. The generic weather regression requires a clean refused result with `evidence_status: insufficient_evidence`.
- A sparse successful model rewrite now retains the required topic vocabulary. Trace separately records raw validated `llm_output`, merged `expanded_terms`, `expansion_origin` and the actual retrieval query. Original questions remain unchanged for evidence/generation/citations.
- The complete removal inventory is `TOPIC_REMOVAL_REPORT.md`; whole-workspace scan result is `removal-scan.json`.
- Fresh browser checks on both vector DB and RRF produced visible clean withholding messages and no application/JavaScript exception. The actual terminal traceback is in `cleanup-ui-runtime-errors.log`: Pinecone readiness lookup raises sanitized ProviderError because network access is denied. Screenshot: `screenshots/current-clean-refusal.png`.
- The original redacted exception still cannot be established from its missing original traceback. Saved failure payloads render without exception on current code. Fresh supported-answer certification remains blocked by provider access; the unit/integration success matrix uses controlled provider responses with the real corpus.
- Top-five tables above are the latest **recorded** live candidate scores, not newly fabricated or freshly verified results. Source metadata origin is explicitly labelled.

Next step: run `python -m scripts.live_ui_matrix` in the network-enabled terminal to verify new supported answers and capture complete new traces.
