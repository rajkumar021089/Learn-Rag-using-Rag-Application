# Corpus Manifest

## Scope and verification

Inventory scanned only from `data/raw/pdfs/` and `data/raw/transcripts/`, including nested files. Filenames and extensions are verified from disk; topics are inferred from filenames. PDF text availability has been inspected with PyMuPDF; topics remain inferred from filenames. Included/excluded indicates corpus eligibility, not ingestion status.

## Inventory

File names are relative to the raw folder identified in Notes.

| File name | Type | Topic | OCR needed | OCR status | Included/excluded | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| ai_agent_memory_handout_v2.pdf | PDF | AI agent memory | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| Rag_Evals_Handout.pdf | PDF | RAG evaluation | Yes | Done | Included | Local Tesseract 5.4.0, English, 300 DPI; 8/8 pages; 13223 text characters; output: data/processed/ocr/Rag_Evals_Handout.txt. |
| RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | PDF | RAG patterns and retrieval strategies | Yes | Done | Included | Local Tesseract 5.4.0, English, 300 DPI; 8/8 pages; 23957 text characters; output: data/processed/ocr/RAG_Patterns_and_Retrieval_Strategies_Handout.txt. |
| TGA-RAG-Handout-01-Beyond-Prompting.pdf | PDF | Beyond prompting and RAG foundations | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-02-Context-Engineering (1).pdf | PDF | Context engineering | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-03-Vector-Databases (1).pdf | PDF | Vector databases | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf | PDF | Chunking, embeddings and retrieval | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | PDF | Hybrid search and reranking | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-06-RAG-Pipeline-Architecture.pdf | PDF | RAG pipeline architecture | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-07-Evaluating-Retrieval-Quality.pdf | PDF | Evaluating retrieval quality | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | PDF | GraphRAG and structured retrieval | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| Vectorless_vs_Vector_Retrieval_Handout.pdf | PDF | Vectorless versus vector retrieval | Yes | Done | Included | Local Tesseract 5.4.0, English, 300 DPI; 8/8 pages; 16518 text characters; output: data/processed/ocr/Vectorless_vs_Vector_Retrieval_Handout.txt. |
| Week_2_Office_Hours_Handout.pdf | PDF | Week 2 Office Hours | Yes | Done | Included | Local Tesseract 5.4.0, English, 300 DPI; 6/6 pages; 10601 text characters; output: data/processed/ocr/Week_2_Office_Hours_Handout.txt. |
| Week_2_Session_1_Live_Chat_Handout.pdf | PDF | Week 2 Session 1 live chat | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| Week_2_Session_2_Live_Chat_Handout.pdf | PDF | Week 2 Session 2 live chat | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| Week-2-Agentic-AI-Bootcamp-Glossary.pdf | PDF | Week 2 agentic AI glossary | No | Not required | Included | In data/raw/pdfs/; text availability verified with PyMuPDF; no OCR performed. |
| gen-academy-rag-session-1-transcript.txt | Transcript (TXT) | RAG Session 1 | N/A | Not required | Included | In data/raw/transcripts/; not processed. |
| gen-academy-rag-session-2-transcript.txt | Transcript (TXT) | RAG Session 2 | N/A | Not required | Included | In data/raw/transcripts/; not processed. |

## Summary and reconciliation

- PDFs in `data/raw/pdfs/`: **16** (16 files total); all 16 included.
- Transcripts in `data/raw/transcripts/`: **2 TXT files**; both included.
- Total present: **18 files**, all included; no excluded files present.
- `Project.pdf`: **not present in either scanned folder**. It remains excluded by policy and is not a missing corpus requirement.
- OCR required: **4 PDFs** - Vectorless, RAG Patterns, RAG Evals, Office Hours. The other 12 PDFs have extractable text on every page; OCR is not required by this text-availability check.
- Missing/extra files: **none against the expected count of 16 handouts and Sessions 1 and 2 transcripts**. Exact content completeness is not yet verified.
- The previous provisional slots are replaced by actual files. Embeddings occur in the combined Chunking/Embedding/Retrieval filename; no standalone Embeddings or Agentic RAG handout is assumed missing. The actual inventory also includes retrieval evaluation, a glossary, and two live-chat handouts.

The manifest and four OCR text outputs were written. No source files were moved, deleted, renamed, or modified. SHA-256 hashes of all 16 source PDFs were unchanged. No ingestion, indexing, or chunking was performed.

Next step: review OCR text quality before any ingestion or chunking.

## Verified PDF text availability

Method: PyMuPDF `page.get_text().strip()` character count, averaged over all pages (including pages with zero extracted characters). Empty means no extractable text, not necessarily a visually blank page. OCR is Yes when at least one page has zero extracted characters. No means a text layer exists on every page; this does not establish completeness or reading-order quality. These measurements describe original PDF text layers before OCR; OCR text is saved separately as documented below.

| File name | Pages | Average text characters/page | Empty text pages (1-based) | OCR needed |
| --- | --- | --- | --- | --- |
| ai_agent_memory_handout_v2.pdf | 8 | 3086.1 | None | No |
| Rag_Evals_Handout.pdf | 8 | 0.0 | 1, 2, 3, 4, 5, 6, 7, 8 | Yes |
| RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | 8 | 0.0 | 1, 2, 3, 4, 5, 6, 7, 8 | Yes |
| TGA-RAG-Handout-01-Beyond-Prompting.pdf | 5 | 1407.6 | None | No |
| TGA-RAG-Handout-02-Context-Engineering (1).pdf | 5 | 1423.0 | None | No |
| TGA-RAG-Handout-03-Vector-Databases (1).pdf | 5 | 1428.8 | None | No |
| TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf | 5 | 1445.4 | None | No |
| TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | 5 | 1446.2 | None | No |
| TGA-RAG-Handout-06-RAG-Pipeline-Architecture.pdf | 5 | 1424.2 | None | No |
| TGA-RAG-Handout-07-Evaluating-Retrieval-Quality.pdf | 5 | 1473.0 | None | No |
| TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | 5 | 1455.8 | None | No |
| Vectorless_vs_Vector_Retrieval_Handout.pdf | 8 | 0.0 | 1, 2, 3, 4, 5, 6, 7, 8 | Yes |
| Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 11 | 1513.3 | None | No |
| Week_2_Office_Hours_Handout.pdf | 6 | 0.0 | 1, 2, 3, 4, 5, 6 | Yes |
| Week_2_Session_1_Live_Chat_Handout.pdf | 10 | 2229.0 | None | No |
| Week_2_Session_2_Live_Chat_Handout.pdf | 10 | 2273.8 | None | No |

## Local OCR results

Engine: Tesseract 5.4.0 with English data. Pages rendered locally with PyMuPDF at 300 DPI. Source PDFs were opened read-only; no paid or cloud OCR was used. Each output uses `--- PAGE n ---` markers. Character counts exclude markers and separators. Done means every page returned nonempty text; OCR accuracy still needs review.

| File name | OCR status | Pages OCRed | Text characters | Failed pages |
| --- | --- | --- | --- | --- |
| Rag_Evals_Handout.pdf | Done | 8/8 | 13223 | None |
| RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | Done | 8/8 | 23957 | None |
| Vectorless_vs_Vector_Retrieval_Handout.pdf | Done | 8/8 | 16518 | None |
| Week_2_Office_Hours_Handout.pdf | Done | 6/6 | 10601 | None |

## Chunking status

Generated 214 retrievable chunks from 12 text PDFs, 4 OCR text files, and 2 transcripts.
Near duplicates removed: 0; empty chunks: 0; below-target chunks: 11.
Source PDFs and OCR text remain unchanged. No embedding or indexing has been performed.
Counts, token statistics, and five full samples: `data/processed/chunking_report.md`.
Full parent sections: `data/processed/parents.jsonl`; children: `data/processed/chunks.jsonl`.
Token counts use unicode word-or-punctuation tokens (offline; not model BPE).

| Source | Chunks |
| --- | ---: |
| ai_agent_memory_handout_v2.pdf | 8 |
| Rag_Evals_Handout.pdf | 5 |
| RAG_Patterns_and_Retrieval_Strategies_Handout.pdf | 8 |
| TGA-RAG-Handout-01-Beyond-Prompting.pdf | 2 |
| TGA-RAG-Handout-02-Context-Engineering (1).pdf | 2 |
| TGA-RAG-Handout-03-Vector-Databases (1).pdf | 2 |
| TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf | 2 |
| TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf | 2 |
| TGA-RAG-Handout-06-RAG-Pipeline-Architecture.pdf | 2 |
| TGA-RAG-Handout-07-Evaluating-Retrieval-Quality.pdf | 2 |
| TGA-RAG-Handout-08-GraphRAG-Structured-Retrieval.pdf | 2 |
| Vectorless_vs_Vector_Retrieval_Handout.pdf | 5 |
| Week_2_Office_Hours_Handout.pdf | 3 |
| Week_2_Session_1_Live_Chat_Handout.pdf | 8 |
| Week_2_Session_2_Live_Chat_Handout.pdf | 8 |
| Week-2-Agentic-AI-Bootcamp-Glossary.pdf | 6 |
| gen-academy-rag-session-1-transcript.txt | 69 |
| gen-academy-rag-session-2-transcript.txt | 78 |
