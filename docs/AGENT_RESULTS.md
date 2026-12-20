# Agent generation smoke results

Verified on 19 December 2026 using Mistral chat and LangGraph 1.2.14. These are development smoke checks, not a held-out evaluation. The snapshot combines the retained context-window, hybrid, and out-of-corpus checks with the final chunking rerun after numeric-policy improvements.

All three corpus questions passed canonical citation validation, numeric checks, evidence coverage and the grounding audit. out-of-corpus was refused without answer generation. Every retained check used zero agent retries. The graph has 15 nodes and 33 edges; the namespace still has 214 records. Both orchestration engines and failure paths are covered by mock tests.

Coverage and semantic groundedness use fallible LLM assessments. Deterministic gates validate citation identity/provenance and numeric support but do not constitute a proof of every claim. OpenRouter integration was mock-tested; the live checks used Mistral.

## Why RAG if context window 1M?

Status: `answered`.

Answer JSON:

```json
{
  "aishwarya_concept": "Think of the model’s context window like a small desk. Even if your filing cabinet (knowledge base) is huge, only the papers you place on the desk are visible to the model in one call [chunk_d58942bb16cda1069b85]. RAG helps you fetch the right papers and arrange them on that desk so the model can answer using the most relevant, up-to-date information without getting overwhelmed by everything in the cabinet [chunk_7658b857c1c9fbce66c0,chunk_7c7b51c2465b4bb4c6b3].",
  "arvind_builder": "1) Retrieve: query your knowledge base to pull candidate documents matching the user’s question [chunk_7c7b51c2465b4bb4c6b3]. 2) Augment: curate and rank the results, keeping only the most relevant passages and discarding anything that would exceed the model’s token budget [chunk_7658b857c1c9fbce66c0,chunk_7c7b51c2465b4bb4c6b3]. 3) Generate: pass the trimmed context to the LLM for the final answer, ensuring the model sees only what fits on its ‘desk’ [chunk_7658b857c1c9fbce66c0]. Trade-off: broader retrieval risks irrelevant content that must be filtered; tighter curation risks missing key details.",
  "example": "A support bot receives a missing-parcel query. It retrieves the latest tracking status and the relevant delivery policy, discards older unrelated policies, and passes only the focused evidence to the model, which then answers with the correct exception [chunk_d58942bb16cda1069b85].",
  "next_concept": "Context engineering: organizing what the model sees beyond just retrieval—choosing instructions, history, and documents to include or exclude in each call.",
  "quiz_question": "What happens to information outside the model’s context window during a single API call?",
  "citations": [
    {
      "source": "Week_2_Session_1_Live_Chat_Handout.pdf",
      "heading": "MASTERING AGENTIC AI / THIS HANDBOOK COVERS / Context\nEngineering / Documents\n& Chunks / Embeddings\n& Similarity / Indexes\n& Filters / Hybrid Search\n& Ranking / KEY TAKEAWAYS / 01 Context",
      "page": 1,
      "chunk_id": "chunk_d58942bb16cda1069b85"
    },
    {
      "source": "gen-academy-rag-session-1-transcript.txt",
      "heading": "RAG Session 1",
      "page": null,
      "chunk_id": "chunk_7658b857c1c9fbce66c0"
    },
    {
      "source": "gen-academy-rag-session-1-transcript.txt",
      "heading": "RAG Session 1",
      "page": null,
      "chunk_id": "chunk_7c7b51c2465b4bb4c6b3"
    }
  ],
  "confidence": "high"
}
```

Trace summary:

```json
{
  "intent": "concept_explanation",
  "plan": {
    "tools": [
      "memory",
      "hybrid+rerank",
      "vectorless"
    ],
    "queries": [
      "Why RAG if context window 1M?",
      "Why RAG if context window 1M? Beyond Prompting and Grounding Context Engineering",
      "Beyond Prompting and Grounding Context Engineering rag grounding beyond prompting context engineering context window context budget Why RAG if context window 1M?"
    ],
    "candidate_limit": 20,
    "evidence_limit": 5,
    "max_retries": 2,
    "strategy": "Retrieve corpus chunks; rerank once across tools; verify coverage before generating."
  },
  "tools_used": [
    {
      "name": "memory",
      "query": "Why RAG if context window 1M?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 0,
      "latency_ms": 1.69
    },
    {
      "name": "hybrid+rerank",
      "query": "Why RAG if context window 1M?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 20,
      "vector_candidates": 20,
      "bm25_candidates": 20,
      "query_tokens_embedded": 0,
      "latency_ms": 1570.89
    },
    {
      "name": "vectorless",
      "query": "Why RAG if context window 1M?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 10,
      "latency_ms": 18.88
    }
  ],
  "queries": [
    "Why RAG if context window 1M?"
  ],
  "candidate_counts": [
    {
      "attempt": 0,
      "memory": 0,
      "hybrid+rerank": 20,
      "vectorless": 10,
      "merged": 20
    }
  ],
  "selected_chunk_ids": [
    "chunk_7658b857c1c9fbce66c0",
    "chunk_d58942bb16cda1069b85",
    "chunk_7c7b51c2465b4bb4c6b3"
  ],
  "scores": [
    {
      "attempt": 0,
      "rerank_status": "success",
      "rerank_details": {
        "status": "success",
        "model": "mistral-small-latest",
        "candidate_count": 20,
        "truncated_chunks": 0,
        "usage": {
          "prompt_tokens": 15124,
          "total_tokens": 15809,
          "completion_tokens": 685,
          "prompt_tokens_details": {
            "cached_tokens": 0
          },
          "completion_tokens_details": {
            "reasoning_tokens": 0
          },
          "service_tier": "standard"
        }
      },
      "candidates": [
        {
          "chunk_id": "chunk_7658b857c1c9fbce66c0",
          "vector_score": 0.845511436,
          "bm25_score": 6.593161794834379,
          "hybrid_score": 0.024391856160761505,
          "rerank_score": 1.0
        },
        {
          "chunk_id": "chunk_d58942bb16cda1069b85",
          "vector_score": 0.765440583,
          "bm25_score": 5.821682702042349,
          "hybrid_score": 0.028612012987012988,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_7c7b51c2465b4bb4c6b3",
          "vector_score": 0.806693494,
          "bm25_score": 4.01894552672688,
          "hybrid_score": 0.021837033933808127,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_abecae0851c20332730c",
          "vector_score": 0.763656914,
          "bm25_score": 4.133011824854816,
          "hybrid_score": 0.01949367088607595,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_2d8af10cc8ab56c612a8",
          "vector_score": 0.790343,
          "bm25_score": null,
          "hybrid_score": 0.011904761904761904,
          "rerank_score": 0.8
        }
      ]
    }
  ],
  "retry_reason": [],
  "retries": 0,
  "latency_ms": 12796.39,
  "engine": "langgraph",
  "self_checks": [
    {
      "attempt": 0,
      "supported": true,
      "chunk_ids": [
        "chunk_7658b857c1c9fbce66c0",
        "chunk_d58942bb16cda1069b85",
        "chunk_7c7b51c2465b4bb4c6b3"
      ],
      "reason": "evidence_coverage_passed"
    }
  ],
  "reflections": [
    {
      "attempt": 0,
      "supported": true,
      "reason": "grounding_passed",
      "unsupported_fields": []
    }
  ]
}
```

## Hybrid vs reranking?

Status: `answered`.

Answer JSON:

```json
{
  "aishwarya_concept": "Imagine you’re looking for a book in a library. Lexical search is like scanning titles word-for-word—great when you know the exact title. Vector search is like asking a librarian who understands ideas: it finds books that talk about the same topic even if they use different words. Hybrid search does both at once: it hands you a combined list so you don’t miss the exact title or the conceptually related books [chunk_e52ba0d900d4b939f065,chunk_333472d653cb2a99ea11]. Reranking then acts like a second librarian who reads your question and the candidate pages together, moving the most helpful paragraphs to the top so your answer is ready faster [chunk_3c40a95d757978506a6f,chunk_767a78e979ecd5d38347].",
  "arvind_builder": "Start with two retrieval routes: keyword (BM25) for exact terms and vector search for semantic matches. Fuse their ranked lists using Reciprocal Rank Fusion (RRF) to avoid mixing incompatible scores; deduplicate by stable chunk IDs and preserve access filters [chunk_e52ba0d900d4b939f065]. Next, apply a cross-encoder reranker on the top 20–50 candidates to reorder by question–passage relevance; measure latency and relevance against a keyword-only baseline using Precision@k and nDCG@k [chunk_3c40a95d757978506a6f,chunk_767a78e979ecd5d38347]. Trade-offs: reranking improves ordering but cannot recover missing evidence; fusion adds cost and tuning for weights [chunk_3c40a95d757978506a6f,chunk_333472d653cb2a99ea11].",
  "example": "Query: “Can I expense a screen under REM-04?” Keyword route preserves “REM-04” and “expense,” while vector route retrieves passages mentioning “monitor” and “equipment policy.” Hybrid fusion merges both lists; reranking then prioritizes the policy paragraph that explicitly lists eligible items and approval steps [chunk_e52ba0d900d4b939f065,chunk_3c40a95d757978506a6f].",
  "next_concept": "Metadata filtering to restrict retrieval by document type, region, or access level before fusion and reranking",
  "quiz_question": "Which step in the pipeline cannot recover an evidence passage that was never retrieved in the first place?",
  "citations": [
    {
      "source": "TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf",
      "heading": "Hybrid search and reranking / HYBRID SEARCH / & RERANKING / TWO ROUTES TO CANDIDATE EVIDENCE / MERGE RESULTS\nWITHOUT MIXING SCORES / ILLUSTRATIVE CANDIDATE RANKS / A = 1 | C = 2 | B = 4",
      "page": 1,
      "chunk_id": "chunk_e52ba0d900d4b939f065"
    },
    {
      "source": "TGA-RAG-Handout-05-Hybrid-Search-Reranking (1).pdf",
      "heading": "Hybrid search and reranking / RERANK THE\nRETRIEVED CANDIDATES / RETRIEVE MORE, THEN SELECT EVIDENCE / TEST PRECISION\nAND PRACTICAL VALUE / SEARCH QUALITY NEEDS A BALANCED SCORECARD",
      "page": 4,
      "chunk_id": "chunk_3c40a95d757978506a6f"
    },
    {
      "source": "RAG_Patterns_and_Retrieval_Strategies_Handout.pdf",
      "heading": "RETRIEVE REAL DOCUMENTS / THEY CAN BE COMBINED / =) > OF / Fuse\nResults / Decompose Rerank / CANDIDATE CONTEXT / RAG patterns and retrieval strategies / RETRIEVAL & RANKING PATTERNS / FIND THE RIGHT EVIDENCE, THEN RANK IT / LEXICAL RETRIEVAL\nMATCH THE WORDS / STRONG WHEN / («4 METADATA FILTERING\nNARROW THE SEARCH SPACE / Product Doc Type Access Level / ENGINEERING INSIGHT / THE RETRIEVAL PIPELINE / VECTOR RETRIEVAL",
      "page": 5,
      "chunk_id": "chunk_767a78e979ecd5d38347"
    },
    {
      "source": "RAG_Patterns_and_Retrieval_Strategies_Handout.pdf",
      "heading": "‘5 FUSION / COMBINE MULTIPLE RESULT LISTS / +\nCOMBINED CANDIDATES / HYBRID RETRIEVAL\nUSE BOTH SIGNALS / HYBRID RESULT SET / © RERANKING\nRETRIEVE FIRST, JUDGE MORE CAREFULLY / CHOOSING THE STRATEGY / Metadata Filtering / MORE CONTEXT * BETTER CONTEXT / KEY TAKEAWAY / RAG patterns and retrieval strategies / PAGE O7 / AGENTIC RAG &\nCHOOSING A STRATEGY / Q -",
      "page": 6,
      "chunk_id": "chunk_333472d653cb2a99ea11"
    }
  ],
  "confidence": "high"
}
```

Trace summary:

```json
{
  "intent": "comparison",
  "plan": {
    "tools": [
      "memory",
      "hybrid+rerank",
      "GraphRAG"
    ],
    "queries": [
      "Hybrid vs reranking?",
      "Hybrid vs reranking? Hybrid Search Reranking",
      "Hybrid Search Reranking hybrid rrf reciprocal rank fusion rerank reranking cross-encoder Hybrid vs reranking?"
    ],
    "candidate_limit": 20,
    "evidence_limit": 5,
    "max_retries": 2,
    "strategy": "Retrieve corpus chunks; rerank once across tools; verify coverage before generating."
  },
  "tools_used": [
    {
      "name": "memory",
      "query": "Hybrid vs reranking?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 0,
      "latency_ms": 1.98
    },
    {
      "name": "hybrid+rerank",
      "query": "Hybrid vs reranking?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 20,
      "vector_candidates": 20,
      "bm25_candidates": 20,
      "query_tokens_embedded": 0,
      "latency_ms": 1080.09
    },
    {
      "name": "GraphRAG",
      "query": "Hybrid vs reranking?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 10,
      "latency_ms": 3.34
    }
  ],
  "queries": [
    "Hybrid vs reranking?"
  ],
  "candidate_counts": [
    {
      "attempt": 0,
      "memory": 0,
      "hybrid+rerank": 20,
      "GraphRAG": 10,
      "merged": 20
    }
  ],
  "selected_chunk_ids": [
    "chunk_e52ba0d900d4b939f065",
    "chunk_3c40a95d757978506a6f",
    "chunk_333472d653cb2a99ea11",
    "chunk_767a78e979ecd5d38347",
    "chunk_4a39a436af8eeb707350"
  ],
  "scores": [
    {
      "attempt": 0,
      "rerank_status": "success",
      "rerank_details": {
        "status": "success",
        "model": "mistral-small-latest",
        "candidate_count": 20,
        "truncated_chunks": 0,
        "usage": {
          "prompt_tokens": 23161,
          "total_tokens": 23851,
          "completion_tokens": 690,
          "prompt_tokens_details": {
            "cached_tokens": 0
          },
          "completion_tokens_details": {
            "reasoning_tokens": 0
          },
          "service_tier": "standard"
        }
      },
      "candidates": [
        {
          "chunk_id": "chunk_e52ba0d900d4b939f065",
          "vector_score": 0.833564878,
          "bm25_score": 7.863017268835284,
          "hybrid_score": 0.03722943722943723,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_3c40a95d757978506a6f",
          "vector_score": 0.800487399,
          "bm25_score": 8.086308555740949,
          "hybrid_score": 0.035892857142857136,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_333472d653cb2a99ea11",
          "vector_score": 0.802988172,
          "bm25_score": 7.359109353626799,
          "hybrid_score": 0.035820895522388055,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_767a78e979ecd5d38347",
          "vector_score": 0.792746127,
          "bm25_score": 9.362854329055416,
          "hybrid_score": 0.03567213114754098,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_4a39a436af8eeb707350",
          "vector_score": 0.791720212,
          "bm25_score": 9.233791515132461,
          "hybrid_score": 0.03514431239388794,
          "rerank_score": 0.8
        }
      ]
    }
  ],
  "retry_reason": [],
  "retries": 0,
  "latency_ms": 15958.55,
  "engine": "langgraph",
  "self_checks": [
    {
      "attempt": 0,
      "supported": true,
      "chunk_ids": [
        "chunk_e52ba0d900d4b939f065",
        "chunk_3c40a95d757978506a6f",
        "chunk_333472d653cb2a99ea11",
        "chunk_767a78e979ecd5d38347",
        "chunk_4a39a436af8eeb707350"
      ],
      "reason": "evidence_coverage_passed"
    }
  ],
  "reflections": [
    {
      "attempt": 0,
      "supported": true,
      "reason": "grounding_passed",
      "unsupported_fields": []
    }
  ]
}
```

## Chunking overlap why?

Status: `answered`.

Answer JSON:

```json
{
  "aishwarya_concept": "Imagine you’re reading a story where the hero’s big decision is split across two pages: the rule on page 1 and the condition on page 2. If you split the story exactly at the page break, a search for “hero’s decision” might only return the rule without the condition, giving an incomplete answer. Overlap is like keeping the last sentence of page 1 and the first sentence of page 2 together in both chunks, so the full meaning stays intact even when the split happens in the middle of a thought [chunk_061767cd01849bbae941,chunk_b40a669747858c22480e,chunk_1c1de96a8dc7fd2b24d6].",
  "arvind_builder": "1) Identify natural boundaries (headings, paragraphs) and decide where splits can break meaning. 2) After splitting, add overlap by repeating the last few lines of a chunk as the first lines of the next chunk to preserve continuity at boundaries [chunk_061767cd01849bbae941,chunk_b40a669747858c22480e]. 3) Store each chunk with its original provenance so you can cite where evidence came from later [chunk_c0f37571ea481e26a9b2]. 4) Evaluate whether the overlapped chunks still support complete answers; if not, adjust boundaries and overlap until each unit contains a coherent idea [chunk_061767cd01849bbae941].",
  "example": "A remote-work policy has a heading “Monitors may be reimbursed,” a rule “Monitors may be reimbursed,” and a condition “Approval must be recorded.” If the split happens between the rule and the condition, retrieving only the rule leaves the approval requirement missing. Overlap keeps the last line of the rule chunk and the first line of the condition chunk in both adjacent chunks, so the full policy unit is preserved [chunk_061767cd01849bbae941].",
  "next_concept": "Parent-child retrieval: embedding small precise chunks for retrieval while passing larger parent chunks to the LLM for richer context.",
  "quiz_question": "Why does overlap help when chunking a document?",
  "citations": [
    {
      "source": "TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf",
      "heading": "Chunking, embeddings and retrieval / CHUNK DOCUMENTS\nWITHOUT LOSING MEANING / KEEP A CONDITION WITH ITS RULE / EMBED CONTENT\nWITH A CLEAR CONTRACT",
      "page": 1,
      "chunk_id": "chunk_061767cd01849bbae941"
    },
    {
      "source": "gen-academy-rag-session-1-transcript.txt",
      "heading": "RAG Session 1",
      "page": null,
      "chunk_id": "chunk_b40a669747858c22480e"
    },
    {
      "source": "gen-academy-rag-session-1-transcript.txt",
      "heading": "RAG Session 1",
      "page": null,
      "chunk_id": "chunk_1c1de96a8dc7fd2b24d6"
    },
    {
      "source": "gen-academy-rag-session-1-transcript.txt",
      "heading": "RAG Session 1",
      "page": null,
      "chunk_id": "chunk_c0f37571ea481e26a9b2"
    }
  ],
  "confidence": "high"
}
```

Trace summary:

```json
{
  "intent": "concept_explanation",
  "plan": {
    "tools": [
      "memory",
      "hybrid+rerank",
      "vectorless"
    ],
    "queries": [
      "Chunking overlap why?",
      "Chunking overlap why? Chunking and Retrieval",
      "Chunking and Retrieval chunk chunking overlap Chunking overlap why?"
    ],
    "candidate_limit": 20,
    "evidence_limit": 5,
    "max_retries": 2,
    "strategy": "Retrieve corpus chunks; rerank once across tools; verify coverage before generating."
  },
  "tools_used": [
    {
      "name": "memory",
      "query": "Chunking overlap why?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 0,
      "latency_ms": 1.79
    },
    {
      "name": "hybrid+rerank",
      "query": "Chunking overlap why?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 20,
      "vector_candidates": 20,
      "bm25_candidates": 20,
      "query_tokens_embedded": 0,
      "latency_ms": 1637.86
    },
    {
      "name": "vectorless",
      "query": "Chunking overlap why?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 4,
      "latency_ms": 7.07
    }
  ],
  "queries": [
    "Chunking overlap why?"
  ],
  "candidate_counts": [
    {
      "attempt": 0,
      "memory": 0,
      "hybrid+rerank": 20,
      "vectorless": 4,
      "merged": 20
    }
  ],
  "selected_chunk_ids": [
    "chunk_061767cd01849bbae941",
    "chunk_b40a669747858c22480e",
    "chunk_1c1de96a8dc7fd2b24d6",
    "chunk_c0f37571ea481e26a9b2",
    "chunk_6622ce72dbea5e79817f"
  ],
  "scores": [
    {
      "attempt": 0,
      "rerank_status": "success",
      "rerank_details": {
        "status": "success",
        "model": "mistral-small-latest",
        "candidate_count": 20,
        "truncated_chunks": 0,
        "usage": {
          "prompt_tokens": 20176,
          "total_tokens": 20861,
          "completion_tokens": 685,
          "prompt_tokens_details": {
            "cached_tokens": 20154
          },
          "completion_tokens_details": {
            "reasoning_tokens": 0
          },
          "service_tier": "standard"
        }
      },
      "candidates": [
        {
          "chunk_id": "chunk_061767cd01849bbae941",
          "vector_score": 0.746401966,
          "bm25_score": 7.689781540767289,
          "hybrid_score": 0.03443223443223443,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_b40a669747858c22480e",
          "vector_score": 0.861080945,
          "bm25_score": 8.85635310832299,
          "hybrid_score": 0.02459016393442623,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_1c1de96a8dc7fd2b24d6",
          "vector_score": 0.813975513,
          "bm25_score": 6.823754064147332,
          "hybrid_score": 0.023098791755508174,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_c0f37571ea481e26a9b2",
          "vector_score": 0.8415277,
          "bm25_score": 3.870431559969876,
          "hybrid_score": 0.02209677419354839,
          "rerank_score": 0.8
        },
        {
          "chunk_id": "chunk_6622ce72dbea5e79817f",
          "vector_score": null,
          "bm25_score": 8.071239651266664,
          "hybrid_score": 0.018548387096774192,
          "rerank_score": 0.8
        }
      ]
    }
  ],
  "retry_reason": [],
  "retries": 0,
  "latency_ms": 12683.58,
  "engine": "langgraph",
  "self_checks": [
    {
      "attempt": 0,
      "supported": true,
      "chunk_ids": [
        "chunk_061767cd01849bbae941",
        "chunk_b40a669747858c22480e",
        "chunk_1c1de96a8dc7fd2b24d6",
        "chunk_c0f37571ea481e26a9b2",
        "chunk_6622ce72dbea5e79817f"
      ],
      "reason": "evidence_coverage_passed"
    }
  ],
  "reflections": [
    {
      "attempt": 0,
      "supported": true,
      "reason": "grounding_passed",
      "unsupported_fields": []
    }
  ]
}
```

## out-of-corpus score today?

Status: `refused`.

Answer JSON:

```json
{
  "aishwarya_concept": "I do not have sufficient evidence in the curated RAG corpus to answer this question.",
  "arvind_builder": "No grounded answer was released. Ask about RAG, chunking, hybrid search, or reranking.",
  "example": "No supported example is available for this question.",
  "citations": [],
  "next_concept": "Choose a corpus topic: RAG or chunking.",
  "quiz_question": "Would you like to explore a RAG topic instead?",
  "confidence": "low"
}
```

Trace summary:

```json
{
  "intent": "out_of_scope",
  "plan": {
    "tools": [
      "memory",
      "hybrid+rerank"
    ],
    "queries": [
      "out-of-corpus score today?",
      "out-of-corpus score today? ",
      "  out-of-corpus score today?"
    ],
    "candidate_limit": 20,
    "evidence_limit": 5,
    "max_retries": 2,
    "strategy": "Retrieve corpus chunks; rerank once across tools; verify coverage before generating."
  },
  "tools_used": [
    {
      "name": "memory",
      "query": "out-of-corpus score today?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 0,
      "latency_ms": 14.72
    },
    {
      "name": "hybrid+rerank",
      "query": "out-of-corpus score today?",
      "attempt": 0,
      "status": "success",
      "candidate_count": 20,
      "vector_candidates": 20,
      "bm25_candidates": 20,
      "query_tokens_embedded": 0,
      "latency_ms": 2643.21
    }
  ],
  "queries": [
    "out-of-corpus score today?"
  ],
  "candidate_counts": [
    {
      "attempt": 0,
      "memory": 0,
      "hybrid+rerank": 20,
      "merged": 20
    }
  ],
  "selected_chunk_ids": [],
  "scores": [
    {
      "attempt": 0,
      "rerank_status": "success",
      "rerank_details": {
        "status": "success",
        "model": "mistral-small-latest",
        "candidate_count": 20,
        "truncated_chunks": 0,
        "usage": {
          "prompt_tokens": 15321,
          "total_tokens": 16003,
          "completion_tokens": 682,
          "prompt_tokens_details": {
            "cached_tokens": 0
          },
          "completion_tokens_details": {
            "reasoning_tokens": 0
          },
          "service_tier": "standard"
        }
      },
      "candidates": [
        {
          "chunk_id": "chunk_fe01451f29928167adae",
          "vector_score": null,
          "bm25_score": 7.713335203051978,
          "hybrid_score": 0.012295081967213115,
          "rerank_score": 0.2
        },
        {
          "chunk_id": "chunk_74079550c0ca8603b998",
          "vector_score": 0.67383796,
          "bm25_score": 4.679561994817733,
          "hybrid_score": 0.023268398268398268,
          "rerank_score": 0.0
        },
        {
          "chunk_id": "chunk_178ee39dc31494975121",
          "vector_score": 0.6764884,
          "bm25_score": 2.7677922647445907,
          "hybrid_score": 0.021212420886075948,
          "rerank_score": 0.0
        },
        {
          "chunk_id": "chunk_99040515fb9a34752a43",
          "vector_score": 0.676322937,
          "bm25_score": 2.718846043641739,
          "hybrid_score": 0.02091346153846154,
          "rerank_score": 0.0
        },
        {
          "chunk_id": "chunk_70f254c37d0e41bc38fe",
          "vector_score": null,
          "bm25_score": 4.6643507774982345,
          "hybrid_score": 0.01875,
          "rerank_score": 0.0
        }
      ]
    }
  ],
  "retry_reason": [],
  "retries": 0,
  "latency_ms": 6357.14,
  "engine": "langgraph",
  "self_checks": [
    {
      "attempt": 0,
      "supported": false,
      "chunk_ids": [],
      "reason": "no_verified_relevant_evidence"
    }
  ],
  "reflections": [
    {
      "attempt": 0,
      "supported": false,
      "reason": "no_verified_relevant_evidence"
    }
  ]
}
```

Full machine-readable answers and traces: `data/processed/agent_report.json`. Local history: `data/app.db` (includes earlier development refusals; no fabricated quiz results).

Next step: golden-set evaluation before UI.
