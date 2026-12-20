# Mini Arvind & Aishwarya on RAG — Design Document

![System Design Architecture](design-architecture.webp)

## 1. Purpose

Mini Arvind & Aishwarya on RAG is a learning application that teaches Retrieval-Augmented Generation (RAG) by using RAG itself. A beginner asks a question about RAG and receives a grounded, cited answer from a curated corpus of RAG handouts and session transcripts, explained by two mentor personas, with the full retrieval pipeline made visible.

Tagline: Ask anything about RAG. Learn like a beginner, think like a builder.

Core promise: Learn RAG by Using RAG. Every concept used to build the application is also taught to the user inside the application.

## 2. Users and Outcomes

- Beginner learner: understands RAG concepts in simple words with real-time examples.
- Builder learner: understands architecture, trade-offs, implementation steps and failure modes.
- Evaluator: sees working retrieval, citations, refusal behaviour, evaluation metrics and ablation comparison.

Success criteria:
- Answers only from corpus evidence, with citations to source, heading and page/section where available.
- Refuses or says evidence is insufficient for out-of-scope questions.
- Shows retrieval trace: plan, tools used, candidate chunks, reranking, selected evidence, self-check.
- Teaches next concept and offers a quiz question after each answer.
- Evaluation dashboard reports Precision@5, Recall@5, nDCG, groundedness, citation accuracy, refusal accuracy and latency.

## 3. Scope

### In scope
- Corpus ingestion: PDF, Word and transcript text.
- Structure-aware chunking with metadata and parent-child context.
- Embeddings and Pinecone vector index.
- BM25 keyword index, hybrid retrieval with Reciprocal Rank Fusion, reranking.
- Vectorless heading/structure search.
- GraphRAG concept graph for relationships and multi-hop learning paths.
- Agentic RAG orchestration with LangGraph: route, plan, retrieve, rerank, self-check, generate, reflect; maximum 2 retry loops.
- Dual mentor generation: Mini Aishwarya concept teacher, Mini Arvind builder coach.
- RAG X-Ray trace, Concept Map, Compare Lab, Quiz Room, Evaluation Dashboard, Source Library.
- Agent memory for weak topics and learning progress.
- Hosting on Hetzner VM after local build is verified.

### Out of scope
- External web browsing during answer generation.
- Answering from general model knowledge without corpus evidence.
- User accounts, payments, multi-tenant administration.
- Training or fine-tuning foundation models.
- Exact reproduction of real instructors' voices or likeness beyond mentor persona naming requested for the project.

## 4. Concepts Covered

The application implements and teaches all Week 2 RAG concepts:

1. Beyond Prompting: grounding, instruction vs evidence, RAG vs fine-tuning vs tools, citations and limits.
2. Context Engineering: deliberate selection, just-in-time retrieval, token budget, labels/provenance, task state, conflict handling. Memory line: Select, Fetch late, Budget, Label, Verify.
3. Embeddings: semantic similarity, compatible embedding contract, dimension, versioning.
4. Vector Databases: Pinecone index, namespace, metadata filters, ANN/HNSW intuition, source of truth vs derived index.
5. Chunking and Retrieval: structure-aware chunking, overlap, parent-child, metadata, top-k, query rewriting/decomposition.
6. Hybrid Search and Reranking: BM25 exact terms, vector meaning, RRF fusion, cross-encoder/LLM reranking, candidate ceiling.
7. RAG Pipeline Architecture: indexing path vs answering path, naive vs advanced vs agentic RAG, bounded loops, observability.
8. Evaluating Retrieval Quality: golden dataset, Precision@k, Recall@k, nDCG, groundedness, citation checks, ablation.
9. GraphRAG and Structured Retrieval: entities, relationships, local/global search, concept dependencies.
10. Vectorless Retrieval: heading/tree search when structure is strong.
11. Agentic RAG: planner, tool selection, self-check, retry, trajectory evaluation.
12. Agent Memory: working memory, weak-topic memory, learning progress.
13. RAG Patterns: router, rewrite, decompose, compare, quiz generation, refusal.

## 5. System Architecture

```text
User
  -> Streamlit UI (Learning lab colours: bright white/off-white, teal/emerald, soft gold)
  -> LangGraph Agentic RAG Orchestrator
       route -> plan -> retrieve tools -> rerank -> self-check -> generate -> reflect
       Tools:
         - Pinecone vector search
         - BM25 keyword search
         - Hybrid RRF fusion
         - Reranker
         - Vectorless heading search
         - GraphRAG concept graph
         - Glossary lookup
         - Quiz generator
         - Evaluation runner
         - Memory lookup/update
  -> Dual Mentor Answer + Example + Citations + Next Concept + Quiz
  -> RAG X-Ray Trace + Concept Map update

Data layer:
  PDFs / Word / Transcripts
    -> extraction / OCR for image-only PDFs
    -> cleaning and structure detection
    -> chunking with metadata
    -> embeddings
    -> Pinecone index + BM25 index + Graph JSON + chunk store

Hosting:
  Local development first, then Hetzner VM (Ubuntu, Docker, Nginx, firewall 22/80/443)
  LLM/embedding providers via environment variables with spending limits
```

Design image: `docs/design-architecture.webp`

## 6. Data Corpus

Primary corpus:
- 17 RAG handout PDFs saved as RAG handouts.
- RAG Session 1 transcript.
- RAG Session 2 transcript.

Corpus rules:
- Exclude the official project brief PDF from the answer corpus; it is instructions, not learning evidence.
- OCR image-only PDFs before indexing: Vectorless, RAG Patterns, RAG Evals, Office Hours.
- Preserve source name, topic, heading path, page number where available, level and chunk id.
- Deduplicate near-identical chunks.
- Keep rule, condition and example together whenever possible.

## 7. Chunking Design

### PDF
- Extract text page by page with PyMuPDF.
- OCR image-only pages.
- Detect headings, bullets, tables, code and formulas.
- Chunk by heading section first; target 500-800 tokens, overlap 80-120 tokens.
- Tables keep header row repeated in chunk text.
- Parent chunk stores full section; child chunks store retrievable evidence.

### Word
- Parse styles: Heading 1, Heading 2, Normal, List, Table.
- Chunk by heading path; target 500-800 tokens.
- Lists stay together; tables become separate chunks with headers.

### Transcript
- Clean timestamps, filler and repeated phrases.
- Chunk by speaker turn and topic shift; target 400-700 tokens, overlap 60-100.
- Keep question and answer together.
- Metadata includes session, speaker where known, start/end time where available, topic.

### Chunk record
```json
{
  "chunk_id": "rag05_rrf_001",
  "source": "TGA-RAG-Handout-05-Hybrid-Search-Reranking.pdf",
  "topic": "Hybrid Search and Reranking",
  "heading": "Reciprocal Rank Fusion",
  "page": 4,
  "level": "beginner",
  "parent_id": "rag05_rrf_section",
  "text": "...",
  "token_count": 620
}
```

Quality checks: no orphan headings, metadata complete, table headers present, code/formula with explanation, sample 20 chunks manually inspected before indexing.

## 8. Retrieval Design

- Metadata filter first when topic/level/source is known.
- Vector search: semantic recall from Pinecone, cosine similarity.
- BM25 search: exact terms, acronyms, IDs, formulas.
- Hybrid fusion: Reciprocal Rank Fusion, score = 1 / (c + rank).
- Reranking: cross-encoder or LLM reranker over top candidates; select answer-bearing evidence, not merely similar text.
- Vectorless search: heading/tree navigation for structured handouts and glossary definitions.
- GraphRAG: concept nodes and edges such as depends_on, affects, compare_with, next_to_learn; used for Concept Map and multi-hop questions.
- Context assembly: select narrow evidence, label sources, respect token budget, order strongest evidence clearly, preserve citations.

Failure handling:
- Exact ID/acronym failure: increase BM25 weight, larger candidate k, rerank.
- Weak evidence: rewrite/decompose query and retry, maximum 2 loops.
- Still weak: refuse with explanation and suggest a corpus topic to ask about.

## 9. Agentic RAG Design

LangGraph nodes:
```text
route -> plan -> retrieve -> rerank -> self_check -> generate -> reflect
                     ^                         |
                     |---- retry max 2 --------|
```

Intents: concept explanation, comparison, implementation steps, debugging, quiz, evaluation, concept path, out-of-scope.

Planner selects tools based on intent:
- Definition: glossary + vectorless + vector.
- Comparison: hybrid retrieval for both concepts + GraphRAG compare edge.
- Implementation: hybrid + rerank + builder mentor emphasis.
- Multi-hop: GraphRAG traversal + hybrid evidence.
- Exact term/formula: BM25 first, then hybrid.
- Quiz: memory weak topics + concept graph + source evidence.

Before retrieval, the planner requests one small structured query rewrite from the configured Mistral model. Output: rewritten_query, expanded_terms, intent and source_type_hint. Timeout is 12 seconds with no transport retry; malformed/unavailable responses use deterministic synonym expansion. Model intent/source hints are advisory and cannot override explicit filters or original-question routing. Retrieval uses rewritten_query plus expanded_terms; generation, coverage checks and citations retain the original question. Rewrite and actual per-attempt retrieval queries are persisted for replay. Out-of-scope topic drift falls back to the original question.

Self-check gates:
- Evidence supports answer claims.
- Citations point to selected chunks.
- Answer level matches user level.
- No external facts introduced.
- Refusal when evidence is insufficient.

Trajectory is stored for RAG X-Ray: intent, plan, tools, queries, candidate counts, selected chunks, scores, retry reason, latency and cost estimate.

## 10. Generation Design

Provider abstraction through environment variables:
```text
LLM_PROVIDER=mistral|openrouter|ollama|openai
EMBEDDING_PROVIDER=mistral|openai|local
```

Current credits and guardrails:
- Mistral: $60 credits redeemed, $60 monthly and $60 total hard spending limits, alerts at 90% and 100%, auto recharge disabled.
- OpenRouter: $10 Gen Academy grant active, expiry 1 Feb 2027.
- Pinecone: account ready, Default project, 1 API key, 0 indexes before build; create index only after embedding dimension is fixed.
- ChatGPT subscription is for building with Codex/chat, not a Python API runtime key.

Output schema:
```json
{
  "aishwarya_concept": "simple explanation with analogy",
  "arvind_builder": "architecture, steps, trade-offs, failure modes",
  "example": "real-time example",
  "citations": [{"source": "...", "heading": "...", "page": 1, "chunk_id": "..."}],
  "next_concept": "...",
  "quiz_question": "...",
  "confidence": "high|medium|low"
}
```

Prompt contract: answer only from evidence, cite every key claim, say insufficient evidence when needed, keep beginner language first, builder detail second.

## 11. User Interface Design

Visual identity: Learning lab colours — bright white/off-white background, teal/emerald primary, soft gold accents, clean glass cards, readable typography.

Screens:
- Ask Mentors: question box, level selector, mentor mode, dual mentor answer cards, example, citations.
- RAG X-Ray: plan, tools, candidate chunks, fusion/rerank scores, selected evidence, self-check, latency.
- Concept Map: GraphRAG nodes/edges, mastered/weak/next states.
- Compare Lab: Vector vs BM25 vs Hybrid vs Hybrid+Rerank vs Vectorless vs Agentic on same question.
- Quiz Room: generated questions, explain-back, weak-topic update.
- Evaluation Dashboard: golden set metrics, ablation table, failure cases.
- Source Library: handouts/transcripts, chunk counts, OCR status, index status.

UI implementation: Streamlit with custom CSS for speed and reliable Python integration; custom HTML/CSS only if time permits after core retrieval works.

## 12. Evaluation Design

Golden dataset: 30 questions minimum.
- 20 answerable concept/implementation/comparison questions with expected source chunks.
- 5 hard exact-term/formula questions.
- 5 unanswerable/out-of-scope questions that must refuse.

Metrics:
- Precision@5, Recall@5, nDCG@5.
- Groundedness: claims supported by citations.
- Citation accuracy: cited chunk contains claim.
- Refusal accuracy.
- Latency and estimated cost per answer.
- Ablation: Vector only, BM25 only, Hybrid, Hybrid+Rerank, Agentic full.

Evaluation is shown in UI and README with honest limitations.

## 13. Project Structure

```text
mini-arvind-aishwarya-rag/
  AGENTS.md
  README.md
  .env.example
  docs/
    DESIGN.md
    design-architecture.webp
  skills/
    mini-arvind-aishwarya-rag/
      SKILL.md
  data/
    raw/
    processed/
    golden/
  src/
    ingestion.py
    chunking.py
    embeddings.py
    vector_store.py
    bm25_index.py
    hybrid.py
    rerank.py
    vectorless.py
    graphrag.py
    agent_router.py
    agent_planner.py
    tools.py
    agent_loop.py
    self_check.py
    generation.py
    memory.py
    evaluation.py
    trace.py
  app/
    streamlit_app.py
  tests/
```

Engineering rules:
- AGENTS.md and RULES.md at repo root; common agent-agnostic skills folder.
- No secrets in Git; `.env` local only, `.env.example` without real keys.
- Human owns every line; review, test and verify before deployment.
- Small prompts, run/test each step, screenshot/error check before next step.

## 14. Hosting Design

Phase 1: local Windows VS Code/Codex build and demo.
Phase 2: Hetzner VM hosting after local verification.
- Ubuntu server, 4 GB RAM minimum, 8 GB safer for Docker + app.
- Docker Compose for app, Nginx reverse proxy, HTTPS, firewall 22/80/443 only.
- Environment variables on server, never committed.
- Spending limits remain on Mistral/OpenRouter; app rate limit and token budget in code.
- Backups: GitHub repo, corpus manifest, index rebuild script; Pinecone index can be recreated from processed chunks.

Hetzner current state checked 19 Dec 2026: account active under rajuavail@gmail.com, Default project, 0 servers, December usage $0, invoices settled. Create server only when deployment is approved.

## 15. Build Plan

1. Project setup: folder, AGENTS.md, docs/DESIGN.md, SKILL.md, README.md, .env.example.
2. Corpus preparation: copy handouts/transcripts, exclude project brief, OCR image-only PDFs, manifest.
3. Ingestion and chunking: PDF/Word/transcript parsers, chunk JSON, quality sample.
4. Embeddings and Pinecone: fix embedding model/dimension, create index, upsert chunks, verify query.
5. Retrieval: BM25, hybrid RRF, reranking, vectorless, GraphRAG concept graph.
6. Agentic orchestration: LangGraph route/plan/tools/self-check/retry/trace.
7. Generation: dual mentor prompt, output schema, citations, refusal.
8. UI: Streamlit glass theme, Ask Mentors, X-Ray, Concept Map, Compare Lab, Quiz, Evaluation, Sources.
9. Evaluation: golden set, metrics, ablation, failure analysis.
10. Submission: README screenshots, Google Doc, video demo under 5 minutes, GitHub link, form submission before deadline.
11. Hosting: Hetzner VM deployment after submission-safe local version works.

Deadline guardrail: target submit Sunday 20 Dec 2026 by 6:00pm Kuwait time; official Builder-of-the-Week cut-off Monday 21 Dec 2026 10:59am Kuwait time.

## 16. Risks and Mitigations

- Scope creep: MVP first — Ask Mentors, X-Ray, citations, evaluation; stretch features after core works.
- OCR quality: inspect extracted text, keep source/page metadata, exclude unreadable chunks rather than inventing.
- API cost: spending limits, token budget, cache embeddings, small models for rerank/self-check where suitable.
- Hallucination: evidence-only prompt, self-check, citations, refusal tests.
- Dimension mismatch: decide embedding model before Pinecone index creation.
- Latency: candidate limits, rerank top candidates only, trace timings.
- Secret leakage: `.env` ignored by Git, masked screenshots, rotate any exposed key.

## 17. Definition of Done

- App runs locally from README instructions.
- User can ask beginner RAG question and receive dual mentor cited answer.
- RAG X-Ray shows tools, chunks, scores and self-check.
- Out-of-scope question refuses correctly.
- Compare Lab shows retrieval method differences.
- Evaluation dashboard shows metrics and ablation.
- Concept Map and Quiz update weak/next topics.
- GitHub repo clean, no secrets, design doc and architecture image included.
- Submission doc, demo video and form completed before deadline.


### Evidence text edits

A record whose source text was redacted after embedding can carry `retrieval_status: requires_reembedding`. Local keyword/heading/graph routes exclude it; vector routes skip its known ID and record the exclusion in trace. Unknown IDs still fail index consistency checks. Rebuild the clean chunk and embedding before restoring retrieval eligibility. This prevents edited evidence from silently using an older vector.


### Validation of literal source arrays

Citation parsing distinguishes bracketed numeric arrays from reference groups. Numerical arrays remain subject to numeric grounding and must have a separate selected-chunk citation. Schema/citation/groundedness validation diagnostics record controlled failing-field names and a value-free structural summary in trace and local logs; no generated draft text, unknown field names, raw provider bodies or credentials are logged. Source excerpts are permitted for simple concept examples, so generation does not require an unsupported analogy.
