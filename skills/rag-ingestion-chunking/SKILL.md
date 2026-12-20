# RAG Ingestion and Chunking

## Purpose
Prepare clean, traceable corpus chunks from PDF, Word and transcript sources for embedding and retrieval.

## Rules
- Exclude project brief/instruction documents from answer corpus.
- OCR image-only PDFs; inspect extracted text before indexing.
- PDF: page extraction, heading detection, tables/code/formulas preserved, 500-800 tokens, overlap 80-120.
- Word: style-aware Heading 1/2, lists together, tables separate with headers, 500-800 tokens.
- Transcript: clean timestamps/filler, speaker/topic chunks, question+answer together, 400-700 tokens, overlap 60-100.
- Every chunk needs chunk_id, source, topic, heading, page/section where available, level, parent_id, text, token_count.
- Keep rule, condition and example together. No orphan headings.
- Deduplicate near-identical chunks. Sample 20 chunks manually before indexing.

## Output
Processed chunk JSON/JSONL plus corpus manifest with source counts, OCR status, excluded files and chunk totals.
