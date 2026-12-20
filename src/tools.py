"""Allowlisted retrieval and learner-memory tools, sharing existing index logic."""

from src.bm25_index import matches_filters, validate_filters, retrieval_eligible
from src.hybrid import reciprocal_rank_fusion, source_weight
from src.vector_store import source_type
from src.vectorless import HeadingSearch
from src.trace import embedding_preview


class Toolset:
    NAMES = {'vector', 'BM25', 'hybrid+rerank', 'vectorless', 'GraphRAG', 'glossary', 'memory'}

    def __init__(self, retriever, graph, memory):
        self.retriever, self.graph, self.memory = retriever, graph, memory
        self.index = retriever.bm25
        self.headings = HeadingSearch(self.index.chunks)

    def materialize(self, hits, query):
        results = []
        for rank, hit in enumerate(hits, 1):
            chunk = self.index.by_id[hit['chunk_id']]
            if not retrieval_eligible(chunk):
                continue
            prior = source_weight(source_type(chunk), query)
            results.append({**{key: chunk[key] for key in ('chunk_id', 'source', 'heading', 'page', 'text')},
                            'source_type': source_type(chunk), 'vector_score': None, 'bm25_score': None,
                            'hybrid_score': prior / (60 + rank), 'rerank_score': None, **hit})
        return results

    def execute(self, name, query, learner_id='local', filters=None, defer_rerank=False):
        if name not in self.NAMES:
            raise ValueError('Unknown retrieval tool')
        validate_filters(filters)
        trace, extra = {}, {}
        if name == 'memory':
            return {'candidates': [], 'context': {'weak_topics': self.memory.weak_topics(learner_id)}, 'trace': {}}
        if name == 'hybrid+rerank':
            result = self.retriever.retrieve(query, filters=filters, rerank=not defer_rerank)
            return {'candidates': result['ranked_candidates'], 'context': {}, 'trace': result['trace']}
        if name == 'vector':
            before = self.retriever.embedder.tokens
            vector = self.retriever.embedder.embed([{'chunk_id': 'agent-query', 'text': query}])[0]
            raw = self.retriever.vector_store.query(vector, top_k=20, filters=filters)
            hits, quarantined = [], []
            for hit in raw:
                if hit['id'] in self.index.by_id and not retrieval_eligible(self.index.by_id[hit['id']]):
                    quarantined.append(hit['id'])
                    continue
                if hit['id'] not in self.index.by_id or not matches_filters(self.index.by_id[hit['id']], filters):
                    raise ValueError('Vector/local chunk consistency error')
                hits.append({'chunk_id': hit['id'], 'vector_score': hit['score']})
            hits = reciprocal_rank_fusion(hits, [], self.index.by_id, query)
            trace.update(embedding_preview(vector, query))
            trace['pinecone_hits'] = [{'chunk_id': h['id'], 'vector_score': h['score']} for h in raw]
            trace['quarantined_chunk_ids'] = quarantined
            trace['query_tokens_embedded'] = self.retriever.embedder.tokens - before
        elif name == 'BM25':
            raw = self.index.search(query, top_k=20, filters=filters)
            trace['bm25_hits'] = raw
            hits = reciprocal_rank_fusion([], raw, self.index.by_id, query)
        elif name == 'glossary':
            raw = self.index.search(query, top_k=len(self.index.chunks), filters={'source_type': 'glossary'})
            hits = [hit for hit in raw if matches_filters(self.index.by_id[hit['chunk_id']], filters)][:10]
        elif name == 'vectorless':
            hits = self.headings.search(query, top_k=10, filters=filters)
        else:
            result = self.graph.search(query, filters=filters)
            hits = result['hits']
            extra = {'nodes': result['nodes'], 'edges': result['edges']}
        trace['fusion_candidates'] = hits
        return {'candidates': self.materialize(hits, query), 'context': extra, 'trace': trace}


def merge_candidates(groups, limit=20):
    """Deduplicate tool results, retaining best weighted score and route scores."""
    merged = {}
    for group in groups:
        for candidate in group:
            key = candidate['chunk_id']
            if key not in merged:
                merged[key] = dict(candidate)
            else:
                prior = merged[key]
                prior['hybrid_score'] = max(prior['hybrid_score'], candidate['hybrid_score'])
                for field in ('vector_score', 'bm25_score'):
                    if candidate.get(field) is not None:
                        prior[field] = candidate[field]
    return sorted(merged.values(), key=lambda c: (-c['hybrid_score'], c['chunk_id']))[:limit]
