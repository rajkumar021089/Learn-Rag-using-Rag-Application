"""BM25 + Pinecone -> weighted RRF top 20 -> reranked top 5 evidence.

Run smoke checks: python -m src.retrieval --smoke
Query: python -m src.retrieval "What is RRF?" --source-type handout
"""

import argparse
import json
import os
from pathlib import Path
import time
from urllib.parse import quote

from src.bm25_index import BM25Index, SOURCE_TYPES, matches_filters, validate_filters, retrieval_eligible
from src.embeddings import Embeddings, load_env
from src.hybrid import reciprocal_rank_fusion
from src.rerank import Reranker
from src.concept_queries import expand_query, evidence_threshold
from src.trace import embedding_preview
from src.vector_store import VectorStore, source_type as infer_source_type

ROOT = Path(__file__).resolve().parents[1]
SMOKE_QUERIES = ['hybrid search vs reranking', 'chunking overlap', 'GraphRAG vs vector search',
                 'RRF', 'weather forecast']


class Retriever:
    def __init__(self, bm25, embedder, vector_store, reranker, min_relevance=0.35):
        if not 0 <= min_relevance <= 1:
            raise ValueError('Minimum rerank relevance must be between zero and one')
        self.bm25, self.embedder = bm25, embedder
        self.vector_store, self.reranker = vector_store, reranker
        self.min_relevance = min_relevance

    def retrieve(self, query, source_type=None, filters=None, rerank=True):
        """Return evidence plus diagnostic candidates/trace; never generate an answer.

        Successful rerank scores below the relevance threshold are diagnostics only.
        On rerank failure, top hybrid evidence is returned with status 'unverified'
        and null rerank scores, so callers cannot mistake it for validated support.
        """
        if not isinstance(query, str) or not query.strip() or len(query) > 4000:
            raise ValueError('Query must contain 1-4000 characters')
        started = time.perf_counter()
        original_query = query
        query = expand_query(query)
        filters = dict(validate_filters(filters))
        if source_type is not None:
            if source_type not in SOURCE_TYPES or 'source_type' in filters:
                raise ValueError('Invalid or conflicting source_type filter')
            filters['source_type'] = {'$eq': source_type}
        before_tokens = self.embedder.tokens
        before_hits = self.embedder.cache_hits
        vector = self.embedder.embed([{'chunk_id': 'retrieval-query', 'text': query}])[0]
        raw = self.vector_store.query(vector, top_k=20, filters=filters or None)
        vector_hits, quarantined = [], []
        for hit in raw:
            identifier = hit['id']
            if identifier not in self.bm25.by_id:
                raise ValueError('Pinecone index and local chunk store differ; unknown chunk ID')
            if not retrieval_eligible(self.bm25.by_id[identifier]):
                quarantined.append(identifier)
                continue
            if not matches_filters(self.bm25.by_id[identifier], filters):
                raise ValueError('Pinecone returned a chunk outside the requested metadata filter')
            vector_hits.append({'chunk_id': identifier, 'vector_score': hit['score']})
        lexical_hits = self.bm25.search(query, top_k=20, filters=filters)
        fused = reciprocal_rank_fusion(vector_hits, lexical_hits, self.bm25.by_id, query, limit=20)
        candidates = []
        for hit in fused:
            chunk = self.bm25.by_id[hit['chunk_id']]
            evidence = {key: chunk[key] for key in ('chunk_id', 'source', 'heading', 'page', 'text')}
            evidence.update(hit)
            evidence['source_type'] = infer_source_type(chunk)
            candidates.append(evidence)
        ranked = self.reranker.rerank(query, candidates, top_k=5) if rerank else candidates
        rerank_trace = dict(self.reranker.last_trace) if rerank else {'status': 'deferred_to_agent_node'}
        succeeded = rerank_trace['status'] == 'success'
        evidence = ([c for c in ranked if c['rerank_score'] >= evidence_threshold(original_query, c, self.min_relevance)]
                    if succeeded else ranked)
        status = ('supported' if evidence else 'insufficient_evidence') if succeeded else (
            'unverified' if evidence else 'insufficient_evidence')
        return {'query': original_query, 'retrieval_query': query, 'status': status, 'evidence': evidence,
                'ranked_candidates': ranked,
                'trace': {**embedding_preview(vector, query), 'pinecone_hits': vector_hits,
                          'bm25_hits': lexical_hits, 'quarantined_chunk_ids': quarantined, 'filters': filters, 'namespace': self.vector_store.namespace,
                          'vector_candidates': len(vector_hits), 'bm25_candidates': len(lexical_hits),
                          'fused_candidates': len(fused), 'candidate_limit': 20, 'evidence_limit': 5,
                          'original_query': original_query, 'expanded_query': query,
                          'evidence_thresholds': {c['chunk_id']: evidence_threshold(original_query, c, self.min_relevance) for c in ranked},
                          'rrf_k': 60, 'min_rerank_relevance': self.min_relevance,
                          'source_weights': {'handout': 1.20, 'glossary': 1.15, 'live-chat': 1.0,
                                             'transcript': '0.75; 1.10 for session/example queries'},
                          'fusion_candidates': fused, 'rerank': rerank_trace,
                          'query_tokens_embedded': self.embedder.tokens - before_tokens,
                          'embedding_cache_hits': self.embedder.cache_hits - before_hits,
                          'latency_ms': round((time.perf_counter() - started) * 1000, 2)}}


def from_env(root=ROOT):
    """Connect to the existing index with read-only requests; never create/upsert."""
    root = Path(root)
    load_env(root / '.env')
    required = ['EMBEDDING_PROVIDER', 'EMBEDDING_MODEL', 'EMBEDDING_DIMENSION',
                'PINECONE_API_KEY', 'PINECONE_INDEX_NAME', 'PINECONE_NAMESPACE',
                'PINECONE_CLOUD', 'PINECONE_REGION']
    if any(not os.environ.get(key) for key in required):
        raise ValueError('Missing retrieval environment configuration; see .env.example')
    if os.environ['EMBEDDING_PROVIDER'] != 'mistral':
        raise ValueError('Configured embedding provider is not supported by this implementation')
    store = VectorStore(os.environ['PINECONE_API_KEY'], os.environ['PINECONE_INDEX_NAME'],
                        int(os.environ['EMBEDDING_DIMENSION']), os.environ['PINECONE_NAMESPACE'],
                        os.environ['PINECONE_CLOUD'], os.environ['PINECONE_REGION'])
    description = store.transport('https://api.pinecone.io/indexes/' + quote(store.name, safe=''), store.headers)
    if description['dimension'] != store.dimension or description['metric'] != 'cosine':
        raise ValueError('Existing index dimension or metric differs from embedding configuration')
    if not description['status']['ready']:
        raise ValueError('Existing Pinecone index is not ready')
    store.host = 'https://' + description['host']
    embedder = Embeddings(os.environ.get('MISTRAL_API_KEY'), os.environ['EMBEDDING_MODEL'],
                          store.dimension, root / 'data/processed/embeddings.jsonl')
    model = os.environ.get('RERANK_MODEL') or os.environ.get('MISTRAL_LLM_MODEL')
    reranker = Reranker(os.environ.get('MISTRAL_API_KEY'), model,
                        max_chars=int(os.environ.get('RERANK_MAX_CHARS', '6000')))
    return Retriever(BM25Index.load(root / 'data/processed/chunks.jsonl'), embedder, store, reranker,
                     min_relevance=float(os.environ.get('RERANK_MIN_RELEVANCE', '0.35')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?')
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--source-type', choices=sorted(SOURCE_TYPES))
    args = parser.parse_args()
    if not args.smoke and args.query is None:
        parser.error('Provide a query or --smoke')
    retriever = from_env()
    results = []
    for query in SMOKE_QUERIES if args.smoke else [args.query]:
        result = retriever.retrieve(query, source_type=args.source_type)
        results.append(result)
        print(json.dumps({'query': query, 'status': result['status'],
                          'rerank_status': result['trace']['rerank']['status'],
                          'top_5': [{k: v for k, v in c.items() if k != 'text'}
                                    for c in result['ranked_candidates']]}, ensure_ascii=True, indent=2), flush=True)
    output = ROOT / 'data/processed/retrieval_report.json'
    output.write_text(json.dumps(results, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    print('Evidence objects, texts and trace saved: data/processed/retrieval_report.json')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Never echo provider responses, prompts, environment values, or secrets.
        print(f'Retrieval stopped ({type(error).__name__}); check local configuration and provider availability.', flush=True)
        raise SystemExit(1) from None
