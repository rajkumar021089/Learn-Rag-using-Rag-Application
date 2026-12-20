"""Reciprocal Rank Fusion, with explicit query-aware source priors."""

import math

from src.bm25_index import tokenize
from src.vector_store import source_type


def source_weight(kind, query):
    wants_session = bool(set(tokenize(query)) & {'session', 'sessions', 'transcript', 'transcripts',
                                               'example', 'examples', 'instructor', 'instructors'})
    if kind == 'transcript':
        return 1.10 if wants_session else 0.75
    return {'handout': 1.20, 'glossary': 1.15, 'live-chat': 1.0}[kind]


def reciprocal_rank_fusion(vector_hits, bm25_hits, chunks_by_id, query, limit=20, k=60):
    """Sum 1/(60+rank) per route, then multiply once by the source prior.

    Deduplicate within each route and across routes. Raw route scores never mix.
    Unknown IDs are an index/chunk-store consistency failure, not usable evidence.
    """
    if k != 60 or limit < 1:
        raise ValueError('RRF requires k=60 and a positive candidate limit')
    fused = {}
    for hits, score_field in ((vector_hits, 'vector_score'), (bm25_hits, 'bm25_score')):
        seen = set()
        for hit in hits:
            identifier = hit['chunk_id']
            if identifier in seen:
                continue
            seen.add(identifier)
            if identifier not in chunks_by_id:
                raise ValueError('Retrieval returned a chunk ID absent from the local store')
            score = hit[score_field]
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
                raise ValueError('Invalid retrieval score')
            candidate = fused.setdefault(identifier, {'chunk_id': identifier, 'vector_score': None,
                                        'bm25_score': None, 'rrf_score': 0.0, 'rerank_score': None})
            candidate[score_field] = score
            candidate['rrf_score'] += 1 / (k + len(seen))
    for identifier, candidate in fused.items():
        candidate['source_weight'] = source_weight(source_type(chunks_by_id[identifier]), query)
        candidate['hybrid_score'] = candidate['rrf_score'] * candidate['source_weight']
    return sorted(fused.values(), key=lambda hit: (-hit['hybrid_score'], hit['chunk_id']))[:limit]
