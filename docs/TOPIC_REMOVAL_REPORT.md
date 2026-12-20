# Requested topic removal

Every text file changed to remove the requested named topic:

- `README.md`
- `data/app.db`
- `data/processed/chunks.jsonl`
- `data/processed/parents.jsonl`
- `data/processed/retrieval_report.json`
- `data/raw/transcripts/gen-academy-rag-session-2-transcript.txt`
- `docs/AGENT_RESULTS.md`
- `docs/LIVE_UI_FIX_REPORT.md`
- `docs/QUERY_REWRITE_VERIFICATION.md`
- `docs/RETRIEVAL_RESULTS.md`
- `docs/live-verification-errors.log`
- `scripts/live_ui_matrix.py`
- `src/agent_loop.py`
- `src/query_rewrite.py`
- `src/retrieval.py`
- `tests/test_agent.py`
- `tests/test_generation_repair.py`
- `tests/test_query_rewrite.py`
- `tests/test_retrieval.py`
- `tests/test_short_concepts.py`

Historical named questions were removed from local history; incidental mentions in other stored excerpts were explicitly redacted. No historical score was relabelled as a new query result. Source and derived passage text were redacted; the following passage is excluded from all retrieval until re-embedding:

- `chunk_fe01451f29928167adae`

Stale bytecode files removed (regenerated from updated source during testing):

- `scripts/__pycache__/live_ui_matrix.cpython-311.pyc`
- `src/__pycache__/agent_loop.cpython-311.pyc`
- `src/__pycache__/query_rewrite.cpython-311.pyc`
- `src/__pycache__/retrieval.cpython-311.pyc`
- `tests/__pycache__/test_agent.cpython-311.pyc`
- `tests/__pycache__/test_generation_repair.cpython-311.pyc`
- `tests/__pycache__/test_query_rewrite.cpython-311.pyc`
- `tests/__pycache__/test_retrieval.cpython-311.pyc`
- `tests/__pycache__/test_short_concepts.cpython-311.pyc`

- Additional historical log cleaned: `docs/test-results.log`


## Verification

- 21 text/data/history files were cleaned; the complete per-file inventory is above. Nine stale bytecode files were removed and regenerated from current source during testing.
- Full suite: 105 tests passed. The eight-question regression matrix covers successful model rewrite and deterministic fallback. Seven RAG questions retain canonical selected-source citations; a generic weather request is refused with insufficient_evidence.
- Whole-workspace, case-insensitive, no-ignore scan (including hidden and binary files): zero matches. Machine-readable result: `docs/removal-scan.json`.
- No UI style, layout, avatar, CSS or colour changes were made.
- The edited evidence record is quarantined until a clean re-chunk/re-index replaces it; no remote index write or bulk embedding job ran.
