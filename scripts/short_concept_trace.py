"""Print genuine local retrieval scores; no provider or invented rerank scores."""
import json
from pathlib import Path
from src.bm25_index import BM25Index
from src.agent_router import route
from src.embeddings import load_env
from src.graphrag import ConceptGraph
from src.query_rewrite import QueryRewriter
from src.hybrid import reciprocal_rank_fusion


def main():
    root = Path(__file__).resolve().parents[1]
    question = 'Describe vector DB?'
    load_env(root / '.env')
    index = BM25Index.load(root / 'data/processed/chunks.jsonl')
    graph = ConceptGraph.load(root / 'data/processed/concept_graph.json', index)
    rewrite = QueryRewriter.from_env().rewrite(question, route(question, graph), graph)
    expanded = rewrite['retrieval_query']
    lexical = index.search(expanded, top_k=20)
    fused = reciprocal_rank_fusion([], lexical, index.by_id, expanded, limit=20)
    rows = []
    for hit in fused[:5]:
        chunk = index.by_id[hit['chunk_id']]
        rows.append({**hit, **{k: chunk[k] for k in ('source', 'heading', 'page')}})
    trace = {'question': question, 'retrieval_query': expanded,
        'query_rewrite': rewrite,
        'mode': 'local BM25 + single-route weighted RRF; not a completed agent run',
        'status': 'unverified', 'missing': ['Pinecone vector scores', 'provider rerank scores', 'semantic coverage verdict'],
        'top_5': rows}
    (root / 'docs/vector_db_query_trace.json').write_text(json.dumps(trace, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(trace, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
