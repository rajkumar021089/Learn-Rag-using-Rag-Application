# Mini Arvind & Aishwarya on RAG

## Purpose
Build and maintain a learning application that teaches RAG by using RAG: grounded dual-mentor answers, visible retrieval trace, concept map, quiz and evaluation.

## Use When
- Implementing any feature in this project.
- Changing retrieval, generation, UI, evaluation or hosting.
- Preparing README, demo, submission document or screenshots.

## Core Rules
- Answer only from corpus evidence with citations; refuse when evidence is insufficient.
- Implement and teach every Week 2 concept: grounding, context engineering, embeddings, vector DB, chunking, hybrid search, reranking, pipeline architecture, evaluation, GraphRAG, vectorless retrieval, Agentic RAG, agent memory, RAG patterns.
- Dual mentor output always: Mini Aishwarya concept, Mini Arvind builder, real-time example, citations, next concept, quiz question, confidence.
- Agentic RAG orchestrates retrieval; GraphRAG explains concept relationships.
- Maximum 2 agent retry loops. No external browsing during answer generation.
- Learning lab UI colours: bright white/off-white, teal/emerald, soft gold.
- No secrets in Git or chat. Use `.env` locally and `.env.example` without real keys.
- Respect provider spending limits; never raise limits or spend beyond credits without explicit user confirmation.

## Workflow
1. Read `docs/DESIGN.md` before changing architecture.
2. Make one small change at a time; run/test; inspect screenshot/error; then continue.
3. Keep modules separated: ingestion, chunking, embeddings, retrieval, hybrid, rerank, vectorless, graphrag, agent, generation, memory, evaluation, trace, UI.
4. Update README and evaluation results when behaviour changes.
5. Verify definition of done in DESIGN.md before submission/deployment.

## Definition of Done
Local app runs, cited dual-mentor answer works, X-Ray trace visible, refusal works, Compare Lab works, evaluation metrics shown, GitHub clean, submission artefacts ready.
