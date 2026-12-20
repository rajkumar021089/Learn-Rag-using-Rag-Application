# Mini Arvind & Aishwarya on RAG

**Ask anything about RAG. Learn like a beginner, think like a builder.**

A learning application that teaches Retrieval-Augmented Generation by using RAG itself. A beginner asks a question about RAG and receives a grounded, cited answer from a curated corpus of RAG handouts and session transcripts, explained by two mentor personas, with the full retrieval pipeline made visible.

- **Mini Aishwarya** — concept teacher: simple explanation with an analogy.
- **Mini Arvind** — builder coach: architecture, steps, trade-offs, failure modes.
- **RAG X-Ray** — plan, tools used, candidate chunks, reranking, selected evidence, self-check.
- **Concept Map, Compare Lab, Quiz Room, Evaluation Dashboard, Source Library.**

Full design: [`docs/DESIGN.md`](docs/DESIGN.md) · Architecture image: `docs/design-architecture.webp`

## Project structure

```text
.
├── AGENTS.md                  # instructions for any AI coding tool
├── RULES.md                   # engineering and AI-assisted coding rules
├── README.md
├── .env.example               # variable names only — never commit a real .env
├── docs/
│   ├── DESIGN.md
│   └── design-architecture.webp
└── skills/                    # common, agent-agnostic skills
    ├── mini-arvind-aishwarya-rag/SKILL.md
    ├── rag-ingestion-chunking/SKILL.md
    ├── agentic-rag-orchestration/SKILL.md
    ├── rag-evaluation/SKILL.md
    ├── secure-ai-assisted-coding/SKILL.md
    └── code-review-security/SKILL.md
```

Application code (`app/`, `src/`, `tests/`, `data/`) is added step by step during the build.

## Local chunking

Requires Python 3.10+ and PyMuPDF. Install the pinned PDF extraction dependency:

```powershell
python -m pip install -r requirements-chunking.txt
python scripts/chunk_corpus.py
python -m unittest discover -s tests -v
```

The script reads the manifest allowlist: 12 text PDFs via PyMuPDF, four existing
page-marked OCR text files, and two session transcripts. It excludes `Project.pdf`
and leaves source files unchanged. It makes no API calls and creates no index.

Implementation: `src/chunking.py`; runner: `scripts/chunk_corpus.py`.
Outputs under `data/processed/`:

- `chunks.jsonl`: retrievable children with required metadata, page spans, and
  transcript turn timestamps/speakers where available.
- `parents.jsonl`: full grouped sections referenced by `parent_id`.
- `chunking_report.json` and `chunking_report.md`: counts, exceptions, and five
  complete sample chunks. The manifest also receives per-source chunk counts.

PDF/OCR targets are 500–800 tokens with 100-token overlap; transcript targets are
400–700 with 80-token overlap. Overlap applies within a parent section. Adjacent
short sections are combined; intact units and final remainders may remain below
target. Heading detection is heuristic. Paragraphs, lists, and PDF block layout
are retained; complex table/column reading order and OCR accuracy need review.
Oversized indivisible units use a flagged fallback split. Difficulty defaults to
`mixed` until classified. Near-deduplication uses five-token shingle Jaccard
similarity of at least 0.92 and preserves alternative citation origins.

Token counts use a deterministic local Unicode word-or-punctuation tokenizer,
not provider BPE tokens. This keeps the step offline; model token budgets must be
checked after selecting the embedding/generation tokenizer. No tokenizer download
or new tokenizer dependency is required. Tests use the standard-library `unittest`.

## Setup (as the build progresses)

### Embeddings and Pinecone indexing only

Uses Python's standard library (no additional dependencies). Set the variables in
`.env.example` in your local `.env`; existing environment variables take precedence.
The contract is Mistral `mistral-embed`, 1024 dimensions, cosine similarity,
serverless index `mini-arvind-aishwarya-rag`, namespace `rag-handouts`.
Cloud and region come from `PINECONE_CLOUD` / `PINECONE_REGION`.

```powershell
python scripts/index_chunks.py --dry-run
python -m unittest discover -s tests -v
python scripts/index_chunks.py
```

The runner validates 214 unique chunks, checks index dimension/metric/deployment
before spending on embeddings, and creates the index only when absent. It never
deletes existing records. An incompatible index stops the run. An unexpected
namespace count also fails verification rather than removing extra records.

Embedding batches default to 16 inputs. Transient HTTP/connection failures have
at most two retries with exponential backoff and jitter. Successful batches are
flushed to `data/processed/embeddings.jsonl`; model, dimension, and text determine
cache identity. Reruns reuse cached vectors, including smoke-query embeddings.
Keep this ignored local cache to avoid paying again; run only one indexing
process at a time. A process failure between API completion and durable cache
write can require paying again for that batch. An incomplete final JSONL line
is recovered; other malformed cache entries stop execution.

Pinecone stores chunk IDs, vectors, and source/source_type/topic/heading/page/
level/parent_id metadata. Full text stays in `chunks.jsonl`. Source types are
`handout`, `transcript`, `glossary`, and `live-chat`; absent pages are represented
by an empty string because Pinecone metadata cannot contain null.

The runner waits for namespace stats and fetches all expected IDs to verify
metadata, then searches for `hybrid search`, `chunking`, and `GraphRAG`, reporting
the top three sources/headings/cosine scores. Additional handout-filtered probes
confirm handout retrieval even when other source types rank higher. These are
dense retrieval smoke tests; BM25/hybrid retrieval, graph traversal, generation,
and UI are future steps.

The ignored local `data/processed/indexing_report.json` records verification,
rankings, actual API token usage, cache hits, and estimated embedding cost for
that run. The preflight estimate uses the chunker's offline tokenizer and can
differ from provider counts. The default estimate is $0.10 per million tokens
([Mistral pricing](https://docs.mistral.ai/models/model-cards/mistral-embed-23-12));
override `EMBEDDING_USD_PER_MILLION_TOKENS` when pricing changes. Pinecone
storage/read/write charges and possible failed-request billing are excluded.
The design records existing Mistral spending limits; the runner does not change
provider account limits. Mock tests make no external calls or charges.

Verified 19 December 2026: 214 namespace records and all 214 IDs/metadata matched
(45 handout, 147 transcript, 6 glossary, 16 live-chat). All 20 tests passed,
including 10 indexing tests. Corpus embeddings used 147,731 provider tokens;
the three query embeddings used 13 tokens, for an estimated $0.0147744 total.
The saved cache served all 217 embeddings with zero provider calls/new tokens.
Handouts appeared in hybrid-search top three; chunking and GraphRAG handouts
were verified with source-type filters. Original OCR heading noise remains in
citation metadata. These smoke checks do not establish retrieval quality metrics.
The indexing step is the prerequisite for the retrieval commands below.

### Hybrid retrieval and evidence reranking

No extra packages are required. `src/bm25_index.py` implements BM25 with positive
Robertson IDF, k1=1.5 and b=0.75 over chunk text, IDs and citation headings/source/
topic. It builds in memory from `chunks.jsonl`; Unicode word tokenization is
case-insensitive and preserves acronyms such as RRF. No stemming is applied.

```powershell
python -m unittest discover -s tests -v
python -m src.retrieval --smoke
python -m src.retrieval "What is RRF?" --source-type handout
```

Set `RERANK_MODEL=mistral-small-latest` in `.env` (or configure another Mistral
chat model). If unset, `MISTRAL_LLM_MODEL` is used. Query embedding and index
configuration reuse the indexing settings. Retrieval only describes and queries
the existing Pinecone index/namespace; it never creates or changes index records.
Query vectors reuse the local embedding cache.

Each route retrieves up to 20 candidates. `src/hybrid.py` deduplicates chunk IDs
and sums **1/(60+rank)** from the vector and BM25 lists, using one-based ranks.
The unweighted sum is `rrf_score`. `hybrid_score` multiplies that sum by a source
prior: handout 1.20, glossary 1.15, live-chat 1.00, transcript 0.75. Transcript
weight becomes 1.10 when the query contains session(s), transcript(s), example(s)
or instructor(s). Source priors affect candidate selection and rerank ties;
the reranker can promote stronger evidence regardless of source.

`src/rerank.py` sends the top 20 fused candidates to Mistral in one JSON-schema
scoring request and returns the top five. It requests relevance scores only,
never an answer, and treats queries/documents as untrusted data. All 20 IDs and
finite scores in [0,1] must validate. HTTP, parsing, incomplete-response, and
validation failures fall back to hybrid order, with null `rerank_score` and an
explicit trace. Provider exception contents are never printed. The shared HTTP
client permits at most two retries for transient failures.

`RERANK_MAX_CHARS` defaults to 6000 characters per candidate sent to the scorer;
returned evidence retains full local text. The trace reports truncation, token
usage, latency, candidate scores and fallback status. `RERANK_MIN_RELEVANCE`
defaults to 0.35. After a successful rerank, lower scoring matches remain in
`ranked_candidates` for diagnosis but are excluded from `evidence`; zero retained
matches produce `insufficient_evidence`. A failed rerank returns hybrid evidence
with status `unverified`. These LLM scores/thresholds are heuristic, not calibrated
probabilities or a guaranteed refusal mechanism.

Programmatic use:

```python
from src.retrieval import from_env

retriever = from_env()
result = retriever.retrieve("Compare GraphRAG and vector search", source_type="handout")
evidence = result["evidence"]
```

Evidence contains `chunk_id`, `source`, `source_type`, `heading`, `page`, full
`text`, `vector_score`, `bm25_score`, `hybrid_score`, and `rerank_score`, plus
`rrf_score` and `source_weight` for inspection. Missing route scores are null.
Provenance and text always come from the local chunk ID lookup, never generated
reranker content. The result also includes `status`, `ranked_candidates`, and
`trace` for a future retrieval display. Optional `filters` support flat metadata
equality, `$eq` and nonempty `$in` on source/source_type/topic/heading/page/level/
parent_id, consistently applied before top-k on both routes. An absent page is
filtered as an empty string, matching Pinecone metadata. Do not supply a
source_type in both `filters` and the `source_type` argument.

The CLI prints top-five metadata/scores and saves complete evidence and traces
to ignored `data/processed/retrieval_report.json`. A single query run overwrites
that report; `--smoke` records all five specified queries. Irrelevant diagnostic
candidates may still be shown for out-of-scope queries; check `status` and
`evidence` before using results. The checks are development smoke tests, not a
held-out golden-set evaluation. No UI, answering, graph traversal, or agent loop
is implemented by this step.

Verified 19 December 2026: all 36 tests passed (16 retrieval tests). All five
live queries completed with validated rerank scores. The four corpus queries
returned five evidence objects each; `out-of-corpus score` returned
`insufficient_evidence` and no evidence (best diagnostic relevance 0.2).
An exact `RRF` query retrieved the hybrid-search handout through BM25 even though
it was absent from vector top 20. GraphRAG reranking promoted the GraphRAG
handout over generic vectorless/vector candidates. The source_type=handout
filter passed on both routes; Pinecone namespace stats remained 214 records.
The first chunking/GraphRAG scoring responses failed validation and exercised
hybrid fallback; structured schema constraints enabled successful reruns.
Development calls consumed 30 new query embedding tokens and 145,279 total
reranker tokens including those two discarded responses. The five retained
results account for 103,331 reranker tokens. Reranker calls are not cached;
repeating the smoke command incurs new scoring usage. Existing Mistral spending
limits remain unchanged. Full evidence, IDs and all score components are in the
local retrieval report; [recorded rankings](docs/RETRIEVAL_RESULTS.md) provide a
readable snapshot. This is a development check on the requested queries, not a
claim about held-out accuracy. Original OCR heading noise remains unchanged.
The retrieval step is the prerequisite for generation and orchestration below.

### Grounded generation and bounded agent orchestration

```powershell
python -m unittest discover -s tests -v
python -m src.agent_loop --smoke
python -m src.agent_loop "Why RAG if context window 1M?"
python -m src.agent_loop "Hybrid vs reranking?" --level builder
```

Set `LLM_PROVIDER=mistral` and `MISTRAL_LLM_MODEL` in `.env` for Mistral chat.
Alternatively set `LLM_PROVIDER=openrouter`, `OPENROUTER_LLM_MODEL`, and
`OPENROUTER_API_KEY` to use an OpenRouter model supporting JSON-schema output.
Generation and self-checks use this configured provider; the existing embeddings
and relevance reranker continue using their Mistral settings. No automatic
provider switch occurs. `.env` stays local and is never logged.

LangGraph is used when available; `requirements-agent.txt` pins the optional
engine version used here. Without it, the standard-library state machine runs
the same nodes. `--engine state-machine` explicitly selects that implementation.
The workflow is:

```text
route -> plan -> retrieve -> rerank -> self_check -> generate -> reflect
                   ^                    |                         |
                   +--- retry ----------+-------------------------+
```

`MAX_AGENT_RETRIES` must be 0, 1, or 2 (default 2). This is one shared retry budget
across failed evidence checks, generation validation and post-generation audits,
not two retries per node. Attempts use bounded topic-based query expansion.
An out-of-scope route still retrieves and checks evidence; without relevant
verified evidence it refuses immediately. HTTP retries are separately bounded
by the shared transport. Providers' spending limits are never changed.

Router and planner use deterministic intent/topic matching and an allowlist of
tools. Plans select vector, BM25, hybrid+rerank, vectorless heading search,
GraphRAG, glossary and learner memory as appropriate. The agent defers hybrid
reranking to its explicit `rerank` node: merged/deduplicated candidates are capped
at 20, then scored once and reduced to five. `Retriever.retrieve` keeps its
existing default behavior; the new `rerank=False` option exposes pending
candidates to orchestration. Metadata `filters` in `Agent.run` apply to each
corpus tool. Unknown tools cannot execute arbitrary code or web requests.

`data/processed/concept_graph.json` contains all 13 Week 2 topic groups, with
BM25 and reranking as separate nodes (15 nodes total), and curated
`depends_on`, `affects`, `compare_with`, `next_to_learn` edges. Every retrieval
pointer references an existing chunk. This is a curated learning/navigation
graph, not an automatically extracted or independently validated knowledge
graph. Edge pointers propose candidates; graph labels and edges are never
treated as factual answer evidence. Vectorless search uses headings/topics only.

`self_check` first requires validated rerank relevance and an LLM evidence
coverage verdict for the original question. Failed/unverified reranking cannot
authorize generation. `generation.py` requests the required dual mentor JSON
schema, with inline chunk-ID references and canonical source/heading/page/ID
citations. A deterministic pass attaches a missing citation entry only when its
inline ID already belongs to selected evidence; it never invents IDs or repairs
altered provenance. Unknown citations and mismatched metadata fail validation.
Grouped inline references such as `[chunk_a, chunk_b]` validate each ID. Numeric
details in core answer fields must occur in that field's cited passage(s) or the
question's explicit premise; numbered implementation steps are excluded from
this check. This catches unsupported decorative quantities, while the LLM
audit still checks meaning, units, and the conditional use of query premises.
`reflect` separately audits every answer field against cited evidence and the
requested level. Failed audits trigger a bounded retry or a deterministic
schema-shaped refusal with empty citations and low confidence. The 1M context
window premise is treated hypothetically unless verified by the corpus.

The returned object contains `question`, `status` (`answered`/`refused`), `answer`,
`trace`, and `conversation_id`. `answer` has exactly `aishwarya_concept`,
`arvind_builder`, `example`, `citations`, `next_concept`, `quiz_question`,
`confidence`. Trace includes intent, plan, actual tool calls, queries, candidate
counts, selected IDs, all retrieval/rerank scores, retry reasons, node timings,
total latency, model token usage and audit verdicts. Failure traces retain only
exception types and fixed local diagnostics, never raw provider bodies or keys.
Prompts label user queries and documents as untrusted data. Citation checks are
deterministic; coverage/groundedness judgments remain fallible LLM assessments.

`data/app.db` stores conversations and complete traces atomically, plus
`weak_topics` and `quiz_results`. It is local, ignored by Git, and uses
parameterized SQLite queries. Memory is a learning preference, never factual
evidence or an instruction source. Quiz requests can focus retrieval on a
recorded weak topic. Record an explicitly assessed quiz outcome with:

```python
from src.memory import Memory

memory = Memory("data/app.db")
memory.record_quiz("local", "chunking", "Why overlap?", "learner response", correct=False)
memory.weak_topics("local")
```

Wrong quiz responses increase weakness; correct responses reduce it. Provider
failures and learner questions do not silently label a topic as weak. Asking a
quiz question alone does not fabricate a quiz result.

Full smoke answers and traces are saved incrementally to ignored
`data/processed/agent_report.json`; a new run overwrites that report, while
SQLite retains earlier conversations. CLI output is JSON, with no UI. Mistral
calls for reranking, coverage, generation and grounding are charged separately;
query embeddings use the existing cache. Scope is this local agent/generation
step only; no deployment or account configuration is performed.

Verified 19 December 2026: all 60 tests passed. Tests cover both engines, retry
ceilings, coverage/grounding failures, invalid and grouped citations, numeric
support, tool filters, graph pointers, weak-topic quiz focus and SQLite history.
The retained live checks answered the context-window, hybrid/reranking, and
chunk-overlap questions with 3, 4, and 4 citations respectively; out-of-corpus was
refused with no citations and no generation call. Each retained check used zero
agent retries. OpenRouter was mock-tested; live calls used Mistral. SQLite
integrity, foreign keys and exact persisted answer/trace equality were checked
for all four records. Earlier development checks remain in SQLite; no quiz
results or learner weaknesses were fabricated. Namespace stats remain 214.
The concept graph has 15 nodes and 33 edges, all with valid retrieval pointers.
See [answer JSON and trace snapshot](docs/AGENT_RESULTS.md) for the inspected
outputs and the limits of LLM-based grounding judgments. These requested
questions are development checks, not a held-out evaluation.
Next step: golden-set evaluation before UI.

### Streamlit learning workspace

```powershell
python -m pip install -r requirements-ui.txt
python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

Open `http://127.0.0.1:8501`. For a screenshot-ready recorded example, use
`http://127.0.0.1:8501/?example=hybrid`, or click **Explore a verified example**.
That example is labelled as a recorded backend verification; opening the app,
reading the corpus, and viewing the example do not call paid providers.

The seven tabs are Ask Mentors, RAG X-Ray, Concept Map, Compare Lab, Quiz Room,
Evaluation, and Source Library. The palette is bright white/off-white with
teal/emerald and soft gold. Portraits load only from
`app/assets/mini-aishwarya-3d.webp` and `app/assets/mini-arvind-3d.webp`; both were
absent during verification, so AA/AR initials are used. Existing files under the
root `assets/` folder are not substituted for those requested paths.

Ask uses the unchanged `Agent.run` backend. Beginner maps to `beginner`;
Intermediate and Builder map to the existing `builder` profile because the
backend accepts only two levels. The Intermediate UI explains this mapping.
Mentor selection controls which answer cards are shown; the backend still
produces no new model call when that display selection changes. On an explicit
Ask action, the backend
produces its complete checked answer. Numbered passage references make answer
cards readable; the original chunk IDs remain in the citation panel and X-Ray,
with no change to backend data. The status spinner shows the pipeline steps
while waiting and actual completed trace nodes afterwards; it does not
pretend to stream live node completions. X-Ray shows the last result's real
trace, including selections, scores, retries and timings. Concept Map renders
the saved graph and the last answer's suggested next concept.

Compare Lab explicitly runs Vector, BM25, weighted Hybrid, Hybrid+Rerank, and
Agentic for one query and shows top-five source/score tables. Raw Vector/BM25
baselines are ordered by their native scores; fusion/rerank scores retain their
own scale. Agentic also generates a checked answer. Ask and Compare use the
configured provider APIs when clicked. Backend calls are serialized through a
shared lock so mutable backend state and the embedding cache are not accessed
concurrently by UI sessions. No backend algorithms were changed by this step.

Quiz Room uses the current answer's quiz question and a simple keyword-based
practice check, labelled accordingly. It saves explicit attempts with the
existing `Memory.record_quiz` method. Identical resubmission within the same
session is not duplicated. Grades are a learning heuristic, not a semantic
assessment. Learner IDs are isolated per browser session; saved SQLite records
remain after the session ends, without a user-account/login system.

Evaluation displays unmeasured metrics as dashes. It reads numeric metrics from
the top level or a `metrics` object in the first available file among
`data/processed/evaluation_results.json`, `evaluation_report.json`,
`evaluation.json`, or `data/golden/evaluation_results.json`. Supported fields
include `precision_at_5`, `recall_at_5`, `ndcg_at_5`, `groundedness`,
`citation_accuracy`, `refusal_accuracy`, and `latency_ms` (common aliases are
accepted). No evaluation results are fabricated. Source Library reads the
manifest and actual chunks: 16 PDFs, 2 transcripts, 4 completed OCR PDFs,
214 chunks, plus source/topic search and passage browsing.

Ask failures display the sanitized provider diagnostic (or exception type) in
the UI and log a traceback without locals to the terminal, redacting configured
credential values. A failed Ask clears the previous answer and trace so they
cannot be mistaken for a response to the failed question. The page never displays
environment variables, backend object representations, or raw exceptions.
Trace rendering uses an allowlist and removes credential
fields. Streamlit detailed error display and usage telemetry are disabled in
`.streamlit/config.toml`. No UI for entering or viewing API keys is provided.

```powershell
python -m unittest discover -s tests -p test_streamlit_ui.py -v
```

UI checks cover import without provider calls, all seven tabs rendering offline,
mock Ask/Compare behavior, exception masking, explicit/deduplicated quiz saves,
evaluation-file loading and trace redaction. A headless browser verified all
tabs without page errors; screenshots are under `docs/screenshots/`.
Verified locally: 11 UI tests passed, the recorded-example URL prefilled the
question and rendered the answer, and the Streamlit health endpoint returned
`ok`. Desktop and mobile screenshots are saved for review. All seven browser
tabs were inspected; no model calls were needed for these checks.
Next step: golden-set evaluation of the existing backend.

UI repair verification, 20 December 2026: all 72 tests passed (12 UI tests).
The running app reproduced `Hybrid vs reranking?` with Beginner/Arvind and
displayed `ProviderError: Provider connection failed after bounded retries`;
the terminal recorded its traceback. TCP checks to Pinecone and Mistral both
failed with Windows socket permission error 10013 in the restricted environment.
A new live answer and its citations/trace could not be verified here; no recorded
answer was substituted. Both requested WebP files are still missing from
`app/assets/`; the UI uses circular initials until supplied, then circular,
square-cropped portraits with accessible names. White, teal, emerald and gold colours are kept.
Next step: supply the two portrait files and rerun one live Ask where outbound
provider connections are permitted, checking every answer field and citation ID
against the selected trace chunks.

1. Copy `.env.example` to `.env` and fill in your own keys locally. Never commit `.env`.
2. Create a virtual environment and install dependencies once `requirements.txt` exists.
3. Fix the embedding model and dimension **before** creating the Pinecone index.
4. Ingest the corpus, inspect sample chunks, then index.
5. Run the Streamlit UI locally; deploy to the Hetzner VM only after the local build is verified.

## Corpus rules

- Primary corpus: RAG handout PDFs and the two RAG session transcripts.
- The official project brief is excluded from the answer corpus.
- Image-only PDFs are OCR-processed before indexing.
- Answers cite source, heading, and page/section where available; out-of-scope questions are refused.

## Evaluation

Golden question set with Precision@5, Recall@5, nDCG, groundedness, citation accuracy, refusal accuracy, and latency — see `skills/rag-evaluation/SKILL.md`.


### Animated learning experience

The replay uses only the completed run: actual question, explicitly labelled word tokens (the embedding API does not expose its tokenizer), first 32 embedding coordinates and full L2 norm, Pinecone IDs/scores, BM25, RRF, source priors, hybrid scores, rerank order, evidence snippets and the exact generation context payload. Candidate positions use Pinecone score on the horizontal axis and returned rank on the vertical axis, not an embedding projection. Bars are scaled within each score family; hover embedding bars for exact values.

Trace capture persists retrieval routes separately per retry and snapshots evidence before reranking and generation. Old traces show missing states for uncaptured telemetry; no values are reconstructed or borrowed from the current corpus. Up to five evidence cards are shown, with fewer when the evidence gate selects fewer. Refusals release no selected evidence. Playback controls and reduced motion are supported.

Run `python -m streamlit run app/streamlit_app.py`. Open `?replay=latest` to inspect the latest SQLite run without provider calls; `?example=hybrid` remains an explicitly labelled historical example. No new dependencies or environment variables. Use `powershell -NoProfile -File scripts/verify_trace.ps1` from an independent PowerShell terminal for live smoke verification with existing spending limits.

Generation diagnostics include provider, configured model, endpoint host, HTTP status, and a sanitized error type/message. Response bodies, credentials, prompts and evidence are suppressed. HTTP 401/403 indicate authentication/access issues; 422 indicates payload/schema rejection. Network PermissionError indicates execution-environment/firewall denial before the provider is reached. Requests use a 60-second timeout and at most two retries for transient failures. Run `python -m src.agent_loop "Why does chunk overlap help?"` in a network-enabled local terminal to verify a live cited answer.


### Short concept query handling

Simple definitions such as `Describe vector DB?`, `What is chunking?` and `Explain embeddings` expand with topic aliases before the first retrieval. Their definition plan includes BM25, glossary, heading and vector search. The original question remains the question used for generation and semantic coverage checks; the plan and retrieval trace retain the expanded query.

For these narrowly matched questions, a handout/glossary passage naming the concept in both heading and text uses rerank eligibility `min(RERANK_MIN_RELEVANCE, 0.20)`. Other passages/questions keep the configured threshold. Missing rerank scores never qualify. The semantic evidence judge and final cited-answer audit remain required and fail closed when unavailable. Evidence trace records the per-chunk thresholds.

Run `python -m unittest discover -s tests -p test_short_concepts.py -v` for real-corpus retrieval regression tests with controlled provider score/verdict fixtures. out-of-corpus remains `insufficient_evidence` in retrieval and a refusal in the agent. Use `python -m scripts.short_concept_trace` for actual local BM25/RRF/source-weight/hybrid top-five scores; unavailable vector and rerank scores stay null. This diagnostic does not replace the last completed run or claim a live supported answer.


### Generation validation diagnostics

A positive evidence check followed by generation validation failure is a generation error, not a missing-evidence refusal. The generator requests citation IDs only and resolves source/heading/page from selected corpus records. Unknown IDs, duplicate citations, uncited core fields and unsupported numeric claims still fail. The existing maximum two retries receive an allowlisted validation code as repair feedback; no unvalidated answer or raw provider draft is released or logged. X-Ray `generation_runs` records success/failure and the safe validation code. Saved legacy refusals whose final trace says generation failed display the corrected generation-error explanation.

After updating a running installation, restart Streamlit and submit the question again to execute the new backend. `vectordb` is also recognized as a vector database alias. Run `python -m unittest discover -s tests -p test_generation_repair.py -v` for the complete retrieval/generation/validation retry and UI regressions (real corpus with controlled provider responses).


### LLM query rewrite before retrieval

The agent planner makes one structured Mistral rewrite request for each original question, before retrieval. Configure an optional `QUERY_REWRITE_MODEL` in `.env` for a small/fast model; an empty value uses `MISTRAL_LLM_MODEL`. `QUERY_REWRITE_PROVIDER` defaults to `mistral`. No model name is hard-coded in the rewrite logic. The request is capped at 400 output tokens, one transport attempt and a 12-second timeout. Missing configuration, provider errors, malformed JSON or out-of-scope topic drift fall back to deterministic synonyms.

The JSON fields are `rewritten_query`, `expanded_terms`, `intent`, and `source_type_hint`. Vector, BM25 and hybrid retrieval receive the rewritten query plus expansion terms. Source hints and model intent are advisory; original-question routing and explicit user filters remain authoritative. Retries retain the rewrite and may add graph topic aliases. Original questions still drive evidence coverage, generation, citation validation and the final grounding audit. Rewrite text is retrieval data, never factual answer evidence.

X-Ray stores `query_rewrite` with original input, validated output, actual retrieval query, fallback status/reason, latency and numeric usage. The replay shows original question ? recorded rewrite/terms ? actual embedding-query word tokens ? cached/provider embedding preview ? recorded scores. Historical runs with no captured rewrite show a missing state. No old run is retroactively rewritten.

Run `python -m unittest discover -s tests -v`. New regressions cover LLM/fallback rewrite, vector DB/chunking/embeddings answered with canonical citations, out-of-corpus refused without generation, original-question preservation, safe schema failures and out-of-scope drift. Provider responses in these tests are controlled fixtures. `python -m scripts.short_concept_trace` now attempts the configured rewrite and saves actual local BM25, weighted RRF, source priors and hybrid top-five scores to `docs/vector_db_query_trace.json`; missing Pinecone/rerank scores remain null. This diagnostic may incur one small rewrite call and does not replace the last completed agent run.


### Live UI refusal fixes and backend refresh

Backend resources are keyed by the local Python source revision. When source changes, dependent backend modules reload before constructing a fresh agent. This prevents a long-running Streamlit process from retaining an older planner without query rewrite. New traces carry `schema_version: 2` and a captured `query_rewrite`; historical traces keep their true missing states.

RRF and GraphRAG now join vector DB, chunking and embeddings in deterministic fallback expansion. Definition eligibility is lowered only for handout/glossary passages with matching heading/text or a direct definition sentence in the text (needed when OCR omits subsection headings). Semantic coverage and post-generation grounding remain mandatory. GraphRAG grounding failures feed a safe retry diagnostic; basic definitions request a source excerpt instead of invented analogies.

Withheld answers use a clean refusal/warning, including legacy null answer/trace payloads. Generation/validation failures remain identifiable in `failure_stage` and safe diagnostics instead of claiming the corpus lacks evidence. No UI CSS, colours or layout were changed for this repair.

Eight-question regressions cover vector DB, RRF, GraphRAG, chunking, embeddings, hybrid search versus reranking and context windows as answered with citations, plus out-of-corpus as refused, with both successful LLM rewrite and deterministic fallback. These tests use the real corpus and controlled provider responses. Terminal-log reproduction and recorded live top-five scores are documented in `docs/LIVE_UI_FIX_REPORT.md`.


### General refusal and source-text cleanup

Refusal is driven by evidence coverage, not a topic blacklist. `evidence_status` is `insufficient_evidence` when coverage is unsupported; the application returns a clean `refused` result with no citations. The generic negative regression asks about the current weather in Kuwait; no weather keyword appears in the business refusal logic or rewrite prompt. All seven supported regression questions retain selected-chunk citations.

The source-text cleanup redacted one incidental example from a transcript and its derived records. The edited passage carries `retrieval_status: requires_reembedding`; all local, heading, graph and vector routes exclude it until its embedding is rebuilt. Known quarantined vector IDs are skipped and recorded in trace; genuinely unknown IDs still fail consistency checks. No remote index writes or bulk embedding jobs were run. The removal inventory, including historical reports, local history and stale bytecode, is `docs/TOPIC_REMOVAL_REPORT.md`.


For known short concepts, a successful but sparse model rewrite is augmented with the required topic vocabulary before retrieval (maximum 12 deduplicated terms). Trace retains `llm_output` separately from the actual merged `expanded_terms` and records `expansion_origin`, so the replay reflects the query actually used rather than an assumed rewrite.


### Generation validation and safe diagnostics

Bracketed numeric arrays from selected source passages are treated as source data, not citation IDs. For example, a cited source vector `[0.12, -0.34, 0.08, ...]` no longer fails citation syntax. Arrays never satisfy the citation requirement by themselves; unknown IDs and malformed citation groups still fail. Numeric grounding now retains array values, so invented vector coordinates are rejected rather than being stripped before checking.

`generation_runs[].validation` and grounding reflections record an allowlisted diagnostic category (`schema`, `citation`, `groundedness`), validation code, failing field names and generated-answer structure. Structure contains only known field presence, JSON types, lengths, array/reference counts and citation counts. It includes no draft text, unknown field names, unselected identifiers, credentials or provider response bodies. Failed validation is logged at warning level; successful structural checks at info level. The existing X-Ray checks expander shows the structural diagnostics. Safe failure code/field names are passed to the existing bounded retry; maximum agent retries remains two.

Tests include the exact source-array regression, missing/unknown citations, unsupported vector values, grouped references, compact array formatting and secret-safe diagnostic output. See `docs/GENERATION_VALIDATION_FIX.md` for the validation root cause and live verification results.
