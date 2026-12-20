# Agentic RAG Orchestration

## Purpose
Route, plan, retrieve, self-check and generate grounded answers with a visible trajectory.

## Graph
route -> plan -> retrieve -> rerank -> self_check -> generate -> reflect
Retry retrieve only when evidence is weak, maximum 2 loops.

## Tools
Pinecone vector search, BM25 keyword search, hybrid RRF fusion, reranker, vectorless heading search, GraphRAG concept graph, glossary, quiz generator, evaluation runner, memory.

## Routing Guidance
- Definition: glossary + vectorless + vector.
- Comparison: hybrid for both concepts + GraphRAG compare edge.
- Implementation: hybrid + rerank + builder emphasis.
- Multi-hop: GraphRAG traversal + hybrid evidence.
- Exact term/formula/ID: BM25 first, then hybrid.
- Quiz: weak-topic memory + concept graph + evidence.
- Out-of-scope: refuse after evidence check.

## Guardrails
Corpus only, citations required, token budget, latency/cost trace, no external browsing, no answer without evidence, deterministic workflow before extra autonomy.
