# RULES.md — Engineering and AI-Assisted Coding Rules

These rules apply to every human and AI contributor, regardless of tool.

## Ownership
- A named human owns every change. AI-generated code is a draft until reviewed, tested, and understood by that owner.
- No direct deployment of unverified AI-generated code.
- The reviewer checks correctness, security, reliability, maintainability, and cost — not only whether it runs once.

## Code quality
- Small functions, clear names, explicit error handling, and no silent failures.
- No duplicated retrieval, chunking, or provider logic; share one implementation.
- Pin dependencies and document any new dependency's purpose before adding it.
- Keep configuration in environment variables; keep secrets out of code, logs, screenshots, and commits.

## RAG-specific rules
- Grounding first: every factual claim in an answer needs selected corpus evidence and a citation.
- Retrieval quality is measured, not assumed: maintain a golden question set and report Precision@5, Recall@5, nDCG, groundedness, citation accuracy, refusal accuracy, and latency.
- Chunking changes require sample inspection and an evaluation run before re-indexing everything.
- Hybrid search must keep BM25 for exact terms, acronyms, IDs, and formulas; vector search alone is not enough.
- Reranking selects answer-bearing evidence, not merely similar text.
- GraphRAG and vectorless search support learning paths and structured lookup; they do not replace evidence citations.
- Agent loops are bounded (maximum 2 retries) and every trajectory is visible in the RAG X-Ray trace.

## Security and privacy
- Least privilege for every API key and cloud resource.
- Firewall exposes only required ports (22, 80, 443 on the Hetzner host); the app port stays behind the reverse proxy.
- Validate uploads, limit file size/type, and never execute content from documents.
- Rotate any credential that appears in a screenshot, log, chat, or commit.

## Review checklist
- [ ] Requirement and design section identified
- [ ] Tests or smoke checks run and output inspected
- [ ] Citations and refusal behaviour verified
- [ ] No secrets or personal data added
- [ ] Cost impact of embedding/LLM calls considered
- [ ] README and `.env.example` updated if setup changed
