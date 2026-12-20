"""Curated Week 2 navigation graph with corpus-backed retrieval pointers.

Edges are authored learning/navigation relationships, not automatically extracted
or independently verified factual claims. Only their linked chunk text is evidence.
"""

import json
from pathlib import Path
import re

from src.bm25_index import matches_filters
from src.vector_store import source_type

TOPICS = [
    ('grounding', 'Beyond Prompting and Grounding', ['rag', 'grounding', 'beyond prompting', 'fine tuning', 'fine-tuning', 'citations']),
    ('context', 'Context Engineering', ['context engineering', 'context window', 'context budget', '1m', 'million tokens']),
    ('embeddings', 'Embeddings', ['embedding', 'embeddings', 'semantic similarity']),
    ('vectors', 'Vector Databases', ['vector database', 'vector search', 'pinecone', 'ann', 'hnsw']),
    ('chunking', 'Chunking and Retrieval', ['chunk', 'chunking', 'overlap', 'parent-child']),
    ('hybrid', 'Hybrid Search', ['hybrid', 'rrf', 'reciprocal rank fusion']),
    ('bm25', 'BM25 Keyword Search', ['bm25', 'keyword', 'lexical', 'exact term']),
    ('reranking', 'Reranking', ['rerank', 'reranking', 'cross-encoder']),
    ('pipeline', 'RAG Pipeline Architecture', ['rag pipeline', 'indexing', 'pipeline architecture']),
    ('evaluation', 'Evaluating Retrieval Quality', ['evaluation', 'evals', 'precision', 'recall', 'ndcg', 'groundedness']),
    ('graphrag', 'GraphRAG and Structured Retrieval', ['graphrag', 'knowledge graph', 'entities', 'relationships', 'multi-hop']),
    ('vectorless', 'Vectorless Retrieval', ['vectorless', 'heading search', 'structure search']),
    ('agentic', 'Agentic RAG', ['agentic', 'agent loop', 'planner', 'orchestration', 'routing']),
    ('memory', 'Agent Memory', ['memory', 'episodic', 'semantic memory', 'procedural']),
    ('patterns', 'RAG Patterns', ['rag patterns', 'query rewriting', 'decompose', 'router', 'refusal']),
]

RELATIONSHIPS = [
    ('context', 'depends_on', 'grounding'), ('embeddings', 'depends_on', 'chunking'),
    ('vectors', 'depends_on', 'embeddings'), ('hybrid', 'depends_on', 'vectors'),
    ('hybrid', 'depends_on', 'bm25'), ('reranking', 'depends_on', 'hybrid'),
    ('pipeline', 'depends_on', 'grounding'), ('graphrag', 'depends_on', 'grounding'),
    ('agentic', 'depends_on', 'pipeline'), ('patterns', 'depends_on', 'pipeline'),
    ('memory', 'depends_on', 'context'), ('chunking', 'affects', 'embeddings'),
    ('context', 'affects', 'grounding'), ('reranking', 'affects', 'evaluation'),
    ('memory', 'affects', 'agentic'), ('vectors', 'compare_with', 'vectorless'),
    ('vectors', 'compare_with', 'graphrag'), ('hybrid', 'compare_with', 'reranking'),
    ('bm25', 'compare_with', 'vectors'),
]
EDGE_TYPES = {'depends_on', 'affects', 'compare_with', 'next_to_learn'}


def build_graph(index, path):
    nodes = []
    for identifier, label, aliases in TOPICS:
        hits = index.search(label + ' ' + ' '.join(aliases), top_k=len(index.chunks))
        hits.sort(key=lambda h: (source_type(index.by_id[h['chunk_id']]) not in ('handout', 'glossary'), -h['bm25_score']))
        nodes.append({'id': identifier, 'label': label, 'aliases': aliases,
                      'chunk_ids': [h['chunk_id'] for h in hits[:4]]})
    by_id = {n['id']: n for n in nodes}
    relations = RELATIONSHIPS + [(a[0], 'next_to_learn', b[0]) for a, b in zip(TOPICS, TOPICS[1:])]
    edges = [{'source': a, 'type': relation, 'target': b,
              'chunk_ids': list(dict.fromkeys(by_id[a]['chunk_ids'][:2] + by_id[b]['chunk_ids'][:2])),
              'provenance': 'curated navigation; chunk pointers are retrieval candidates'} for a, relation, b in relations]
    graph = {'version': 1, 'kind': 'curated_week2_navigation', 'nodes': nodes, 'edges': edges}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(graph, indent=2) + '\n', encoding='utf-8')
    return graph


class ConceptGraph:
    def __init__(self, graph, index):
        self.graph, self.index = graph, index
        self.nodes = {n['id']: n for n in graph['nodes']}
        if len(self.nodes) != len(graph['nodes']):
            raise ValueError('Duplicate concept node')
        for node in graph['nodes']:
            if any(key not in index.by_id for key in node['chunk_ids']):
                raise ValueError('Concept graph points to unknown chunks')
        for edge in graph['edges']:
            if (edge['source'] not in self.nodes or edge['target'] not in self.nodes
                    or edge['type'] not in EDGE_TYPES or any(k not in index.by_id for k in edge['chunk_ids'])):
                raise ValueError('Invalid concept edge')

    @classmethod
    def load(cls, path, index):
        path = Path(path)
        graph = json.loads(path.read_text(encoding='utf-8')) if path.exists() else build_graph(index, path)
        return cls(graph, index)

    def match(self, query):
        return [node['id'] for node in self.graph['nodes'] if any(
            re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', query.casefold()) for alias in node['aliases'])]

    def search(self, query, filters=None, top_k=10):
        matched = self.match(query)
        edges = [e for e in self.graph['edges'] if e['source'] in matched or e['target'] in matched]
        identifiers = list(dict.fromkeys([k for key in matched for k in self.nodes[key]['chunk_ids']] +
                                        [k for e in edges for k in e['chunk_ids']]))
        lexical = {h['chunk_id']: h['bm25_score'] for h in self.index.search(query, top_k=len(self.index.chunks), filters=filters)}
        identifiers = [key for key in identifiers if matches_filters(self.index.by_id[key], filters)]
        identifiers.sort(key=lambda key: (-lexical.get(key, 0), key))
        return {'nodes': matched, 'edges': edges,
                'hits': [{'chunk_id': key, 'graph_score': 1 / (rank + 1)} for rank, key in enumerate(identifiers[:top_k])]}
