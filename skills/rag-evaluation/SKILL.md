# RAG Evaluation

## Purpose
Measure retrieval and answer quality honestly; diagnose which stage failed.

## Golden Set
Minimum 30 questions: 20 answerable, 5 hard exact-term/formula, 5 unanswerable/refusal. Label expected source chunks/headings.

## Metrics
Precision@5, Recall@5, nDCG@5, groundedness, citation accuracy, refusal accuracy, latency, estimated cost.

## Ablation
Compare Vector only, BM25 only, Hybrid, Hybrid+Rerank, Vectorless, Agentic full on same questions.

## Rules
- Separate retrieval failure from generation failure.
- Do not tune on held-out questions and report them as unseen.
- Show failure cases and limitations in README/UI.
- A metric improvement must not hide worse refusal or citation behaviour.
