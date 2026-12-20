"""Eight real provider-backed checks. No drafts or credentials in console output."""
import json
from pathlib import Path
from src.agent_loop import from_env
from src.embeddings import ProviderError

QUESTIONS = [('what is vector DB?', 'answered'), ('What is RRF?', 'answered'),
    ('What is GraphRAG?', 'answered'), ('What is chunking?', 'answered'),
    ('Explain embeddings', 'answered'), ('hybrid search vs reranking', 'answered'),
    ('Why use RAG if context window is huge?', 'answered'), ('What is the current weather in Kuwait?', 'refused')]


def main():
    output = Path(__file__).resolve().parents[1] / 'docs/live_ui_current_verification.json'
    results = []
    try:
        agent = from_env()
    except Exception as error:
        value = {'status': 'blocked', 'error_type': type(error).__name__}
        if isinstance(error, ProviderError):
            value['diagnostic'] = str(error)  # transport guarantees this is sanitized
        output.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(value))
        return 1
    passed = True
    for question, expected in QUESTIONS:
        try:
            result = agent.run(question, learner_id='live-ui-verification')
            trace = result['trace']
            rounds = trace.get('scores', [])
            top = rounds[-1]['candidates'] if rounds else []
            rows = [{k: c.get(k) for k in ('chunk_id', 'source', 'heading', 'page',
                'vector_score', 'bm25_score', 'rrf_score', 'source_weight', 'hybrid_score', 'rerank_score')}
                for c in top[:5]]
            ok = result['status'] == expected and bool(trace.get('query_rewrite'))
            if expected == 'answered':
                selected = set(trace['selected_chunk_ids'])
                ok = ok and bool(result['answer']['citations']) and all(
                    c['chunk_id'] in selected for c in result['answer']['citations'])
            else:
                ok = ok and not result['answer']['citations']
            entry = {'question': question, 'expected': expected, 'status': result['status'],
                'passed': ok, 'trace_id': trace['trace_id'], 'query_rewrite': trace.get('query_rewrite'),
                'checks': trace.get('self_checks'), 'reflections': trace.get('reflections'), 'top5': rows}
        except Exception as error:
            entry = {'question': question, 'passed': False, 'error_type': type(error).__name__}
        results.append(entry)
        passed = passed and entry['passed']
        output.write_text(json.dumps(results, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'question': question, 'passed': entry['passed'], 'status': entry.get('status')}), flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
