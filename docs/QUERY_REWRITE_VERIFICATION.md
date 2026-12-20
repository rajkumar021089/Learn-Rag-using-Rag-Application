# Query rewrite verification

- Full suite: 93 tests passed. Real-corpus tests use controlled LLM/rerank/coverage responses, not live model output.
- Covered: vector DB, chunking and embeddings answered with canonical citations; out-of-corpus refused without generation; failed/malformed rewrite fallback; out-of-scope rewrite drift; original question preserved for coverage, generation and audit; safe usage trace; replay escaping and legacy missing state.
- The actual configured rewrite request failed with sanitized ProviderError in this restricted environment. Deterministic fallback ran and produced the example vector-database expansion. Actual local BM25, RRF, source weights and hybrid top-five scores are in vector_db_query_trace.json. Vector/rerank scores remain null; this is explicitly not a completed agent run.
- Local Streamlit runtime returned ready. Playwright checked the legacy rewrite missing state and all eight replay stages without JavaScript errors. An explicitly labelled screenshot of the actual local rewrite/fallback diagnostic is screenshots/rewrite-fallback-diagnostic.png. No synthetic provider scores are included in this artifact.
- Added optional QUERY_REWRITE_MODEL and QUERY_REWRITE_PROVIDER to .env.example. Existing .env was not edited or printed. Provider key/model values and raw error bodies were not included in trace or logs.
- No index writes, ingestion, bulk embedding, new dependencies or deployment.

Next step: restart Streamlit in the network-enabled terminal and submit a concept query to capture a complete fresh LLM rewrite, vector scores, rerank and cited answer.
