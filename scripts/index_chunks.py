"""Embed/index the prepared corpus, then run three vector retrieval smoke tests."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.embeddings import Embeddings, ProviderError, load_env
from src.vector_store import VectorStore, metadata

QUERIES = ['hybrid search', 'chunking', 'GraphRAG']


def run(dry_run=False):
    load_env(ROOT / '.env')
    required = ['EMBEDDING_PROVIDER', 'EMBEDDING_MODEL', 'EMBEDDING_DIMENSION',
                'PINECONE_INDEX_NAME', 'PINECONE_NAMESPACE', 'PINECONE_CLOUD', 'PINECONE_REGION']
    config = {key: os.environ.get(key, '') for key in required}
    if not all(config.values()):
        raise ValueError('Missing configuration: ' + ', '.join(k for k, v in config.items() if not v))
    # This corpus has a fixed embedding contract; reject accidental configuration drift.
    if (config['EMBEDDING_PROVIDER'], config['EMBEDDING_MODEL'], config['EMBEDDING_DIMENSION'],
        config['PINECONE_INDEX_NAME'], config['PINECONE_NAMESPACE']) != (
            'mistral', 'mistral-embed', '1024', 'mini-arvind-aishwarya-rag', 'rag-handouts'):
        raise ValueError('Configuration differs from the requested embedding/index contract')
    chunks = [json.loads(line) for line in (ROOT / 'data/processed/chunks.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(chunks) != 214 or len({c['chunk_id'] for c in chunks}) != len(chunks):
        raise ValueError('Expected exactly 214 chunks with unique chunk_id values')
    for chunk in chunks:
        metadata(chunk)
        if not isinstance(chunk['text'], str) or not chunk['text'].strip():
            raise ValueError('Empty chunk text')
    rate = float(os.environ.get('EMBEDDING_USD_PER_MILLION_TOKENS', '0.10'))
    report = {'index': config['PINECONE_INDEX_NAME'], 'namespace': config['PINECONE_NAMESPACE'],
              'model': config['EMBEDDING_MODEL'], 'dimension': 1024, 'chunks': len(chunks),
              'source_types': dict(Counter(metadata(c)['source_type'] for c in chunks)),
              'offline_token_estimate': sum(c['token_count'] for c in chunks),
              'usd_per_million_tokens': rate, 'pricing_source': 'https://docs.mistral.ai/models/model-cards/mistral-embed-23-12'}
    if dry_run:
        report['estimated_embedding_usd'] = report['offline_token_estimate'] * rate / 1_000_000
        return report
    store = VectorStore(os.environ.get('PINECONE_API_KEY'), config['PINECONE_INDEX_NAME'],
                        1024, config['PINECONE_NAMESPACE'], config['PINECONE_CLOUD'], config['PINECONE_REGION'])
    # Dimension mismatch must stop before spending on embeddings.
    store.ensure_index()
    embedder = Embeddings(os.environ.get('MISTRAL_API_KEY'), config['EMBEDDING_MODEL'], 1024,
                          ROOT / 'data/processed/embeddings.jsonl',
                          int(os.environ.get('EMBEDDING_BATCH_SIZE', '16')))
    vectors = embedder.embed(chunks)
    corpus_tokens = embedder.tokens
    store.upsert(chunks, vectors)
    report.update(store.verify(chunks))
    query_vectors = embedder.embed([{'chunk_id': 'query:' + q, 'text': q} for q in QUERIES])
    chunk_by_id = {c['chunk_id']: c for c in chunks}
    report['queries'] = []
    for query, vector in zip(QUERIES, query_vectors):
        matches = store.query(vector)
        if len(matches) != 3 or any(m['id'] not in chunk_by_id for m in matches):
            raise ValueError('Query returned missing or unknown chunk ids')
        results = [{'chunk_id': m['id'], 'source': m['metadata']['source'],
                    'heading': m['metadata']['heading'], 'source_type': m['metadata']['source_type'],
                    'score': m['score']} for m in matches]
        handouts = store.query(vector, filters={'source_type': {'$eq': 'handout'}})
        if not handouts or any(m['id'] not in chunk_by_id or m['metadata']['source_type'] != 'handout' for m in handouts):
            raise ValueError('Handout-filtered retrieval verification failed')
        report['queries'].append({'query': query, 'top_3': results,
                                  'handout_in_top_3': any(m['source_type'] == 'handout' for m in results),
                                  'handout_filtered_top_3': [{'chunk_id': m['id'], 'source': m['metadata']['source'],
                                                            'heading': m['metadata']['heading'], 'score': m['score']} for m in handouts]})
    report.update({'corpus_tokens_embedded_this_run': corpus_tokens,
                   'query_tokens_embedded_this_run': embedder.tokens - corpus_tokens,
                   'total_tokens_embedded_this_run': embedder.tokens,
                   'embedding_records_created_this_run': embedder.embedded,
                   'cache_hits_this_run': embedder.cache_hits,
                   'estimated_embedding_usd_this_run': embedder.tokens * rate / 1_000_000,
                   'cost_note': 'Provider-reported tokens; excludes Pinecone storage/read/write charges and uncertain failed-request billing.',
                   'retrieval_mode': 'dense cosine smoke tests only; no hybrid/GraphRAG implementation or generation'})
    output = ROOT / 'data/processed/indexing_report.json'
    output.write_text(json.dumps(report, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='Validate local corpus/config; no API calls')
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.dry_run), indent=2, ensure_ascii=True))
    except (ValueError, OSError, KeyError, TypeError, ProviderError) as error:
        # Do not print arbitrary provider exceptions, request objects, or secret values.
        print(f'Indexing stopped ({type(error).__name__}). ' +
              (str(error) if isinstance(error, (ValueError, ProviderError)) else 'Check local inputs/configuration; details suppressed.'), file=sys.stderr)
        raise SystemExit(1) from None
