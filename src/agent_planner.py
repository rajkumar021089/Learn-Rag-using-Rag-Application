"""Bounded, inspectable retrieval plans; no LLM-controlled tool execution."""


from src.query_rewrite import deterministic_rewrite, retrieval_query


def plan(question, routing, graph, rewrite=None):
    intent = routing['intent']
    tools = {
        'definition': ['glossary', 'BM25', 'vectorless', 'vector'],
        'exact_term': ['BM25', 'hybrid+rerank', 'glossary'],
        'comparison': ['hybrid+rerank', 'GraphRAG'],
        'concept_path': ['GraphRAG', 'hybrid+rerank', 'vectorless'],
        'quiz': ['memory', 'GraphRAG', 'hybrid+rerank'],
        'implementation': ['hybrid+rerank', 'vectorless'],
        'debugging': ['hybrid+rerank', 'BM25'],
        'evaluation': ['hybrid+rerank', 'glossary'],
        'out_of_scope': ['hybrid+rerank'],
        'concept_explanation': ['hybrid+rerank', 'vectorless'],
    }[intent]
    tools = list(dict.fromkeys(['memory'] + tools))
    nodes = [graph.nodes[key] for key in routing['concepts']]
    labels = ' '.join(node['label'] for node in nodes)
    aliases = ' '.join(alias for node in nodes for alias in node['aliases'][:3])
    rewrite = rewrite or {**deterministic_rewrite(question, routing), 'status': 'fallback', 'fallback_reason': 'no_rewrite_client'}
    expanded = retrieval_query(rewrite)
    return {'original_query': question, 'expanded_query': expanded, 'query_rewrite': rewrite,
            'source_type_hint_policy': 'advisory_only; explicit user filters are preserved',
            'intent_policy': 'original_question_route; rewrite intent is advisory',
            'tools': tools, 'queries': [expanded, (expanded + ' ' + labels)[:4000],
                                       (expanded + ' ' + labels + ' ' + aliases)[:4000]],
            'candidate_limit': 20, 'evidence_limit': 5, 'max_retries': 2,
            'strategy': 'Retrieve corpus chunks; rerank once across tools; verify coverage before generating.'}
