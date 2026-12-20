import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def sample_result():
    chunk = json.loads((ROOT / 'data/processed/chunks.jsonl').read_text(encoding='utf-8').splitlines()[0])
    return {'question': 'Why use RAG?', 'status': 'answered', 'conversation_id': 'ui-smoke-test',
        'answer': {'aishwarya_concept': 'Retrieval selects relevant evidence and preserves context.',
            'arvind_builder': 'Select evidence, preserve context and check relevant sources.',
            'example': 'Retrieve a policy passage.', 'citations': [{k: chunk[k] for k in ('source', 'heading', 'page', 'chunk_id')}],
            'next_concept': 'Context engineering', 'quiz_question': 'Why select relevant evidence?', 'confidence': 'medium'},
        'trace': {'intent': 'concept_explanation', 'plan': {'tools': ['hybrid+rerank']}, 'tools_used': [],
            'queries': ['Why use RAG?'], 'candidate_counts': [{'merged': 20}], 'selected_chunk_ids': [chunk['chunk_id']],
            'scores': [], 'retry_reason': [], 'retries': 0, 'latency_ms': 12, 'events': []}}


class StreamlitSmokeTests(unittest.TestCase):
    def setUp(self):
        self.ui = importlib.import_module('app.streamlit_app')
        # AppTest executes the entrypoint as __main__, with its own cached factory.
        self.ui.st.cache_resource.clear()

    def test_import_has_no_backend_or_network_calls(self):
        with patch('src.agent_loop.from_env') as factory, patch('urllib.request.urlopen') as network:
            importlib.reload(self.ui)
        factory.assert_not_called()
        network.assert_not_called()

    def test_all_seven_tabs_render_offline_and_metrics_remain_unmeasured(self):
        with patch('src.agent_loop.from_env') as factory:
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual([tab.label for tab in app.tabs], self.ui.TABS)
        self.assertIn('214', [metric.value for metric in app.metric])
        self.assertIn('16', [metric.value for metric in app.metric])
        self.assertIn('—', [metric.value for metric in app.metric])
        factory.assert_not_called()

    def test_ask_calls_existing_backend_and_updates_answer_and_trace(self):
        agent = Mock()
        agent.run.return_value = sample_result()
        with patch('src.agent_loop.from_env', return_value=agent):
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            app.text_area(key='ask_question').input('Why use RAG?')
            next(b for b in app.button if b.label == 'Ask the mentors →').click().run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(agent.run.call_args.args, ('Why use RAG?',))
        self.assertEqual(agent.run.call_args.kwargs['level'], 'beginner')
        self.assertEqual(app.session_state['last_result']['trace']['intent'], 'concept_explanation')
        self.assertTrue(any('Retrieval selects' in markdown.value for markdown in app.markdown))

    def test_backend_exception_content_is_not_shown(self):
        with patch('src.agent_loop.from_env', side_effect=RuntimeError('private-credential-sentinel')):
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            app.text_area(key='ask_question').input('Why use RAG?')
            next(b for b in app.button if b.label == 'Ask the mentors →').click().run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(app.warning)
        self.assertNotIn('private-credential-sentinel', '\n'.join(e.value for e in app.warning))

    def test_refused_vector_db_and_rrf_with_null_legacy_payload_render_cleanly(self):
        with patch('src.agent_loop.from_env') as factory:
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            for question in ('what is vector DB?', 'What is RRF?'):
                app.session_state['last_result'] = {'question': question, 'status': 'refused',
                                                    'answer': None, 'trace': None}
                app.run(timeout=30)
                self.assertFalse(app.exception)
                self.assertFalse(app.error)
                self.assertTrue(app.warning)
            factory.assert_not_called()

    def test_changing_mentor_updates_cards_without_provider_calls(self):
        with patch('src.agent_loop.from_env') as factory:
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            app.session_state['last_result'] = sample_result()
            app.run(timeout=30)
            next(r for r in app.radio if r.label == 'Learn with').set_value('Aishwarya').run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any('Retrieval selects relevant' in m.value for m in app.markdown))
        self.assertFalse(any('Select evidence, preserve context' in m.value for m in app.markdown))
        factory.assert_not_called()

    def test_hybrid_beginner_arvind_failure_is_visible_and_clears_stale_answer(self):
        from src.embeddings import ProviderError
        with patch('src.agent_loop.from_env', side_effect=ProviderError('Provider connection failed after bounded retries')):
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            app.session_state['last_result'] = sample_result()
            app.text_area(key='ask_question').input('Hybrid vs reranking?')
            app.radio(key='mentor_choice').set_value('Arvind')
            with self.assertLogs(level='ERROR') as logs:
                next(b for b in app.button if b.label.startswith('Ask the mentors')).click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state.get('last_result'))
        self.assertIn('ProviderError: Provider connection failed after bounded retries', app.warning[0].value)
        self.assertIn('ProviderError: Provider connection failed after bounded retries', '\n'.join(logs.output))

    def test_compare_updates_earlier_answer_and_trace_views_without_duplicate_calls(self):
        candidate = dict(json.loads((ROOT / 'data/processed/chunks.jsonl').read_text(encoding='utf-8').splitlines()[0]),
                         vector_score=0.8, bm25_score=3, hybrid_score=0.02, rerank_score=0.9)
        agent = Mock()
        result = sample_result()
        result['trace']['intent'] = 'comparison'
        result['trace']['scores'] = [{'candidates': [candidate]}]
        agent.run.return_value = result
        agent.tools.execute.return_value = {'candidates': [candidate], 'trace': {'rerank': {'status': 'success'}}}
        agent.tools.index.by_id = {candidate['chunk_id']: candidate}
        with patch('src.agent_loop.from_env', return_value=agent):
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            next(b for b in app.button if b.label == 'Compare approaches').click().run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(agent.run.call_count, 1)
        self.assertIn('Comparison', [m.value for m in app.metric])

    def test_quiz_save_is_explicit_and_identical_resubmission_is_not_duplicated(self):
        memory = Mock()
        with patch('src.memory.Memory', return_value=memory):
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            app.session_state['last_result'] = sample_result()
            app.run(timeout=30)
            memory.record_quiz.assert_not_called()
            next(t for t in app.text_area if t.label == 'Your explanation').input('Select relevant evidence to preserve context and sources.')
            next(b for b in app.button if b.label == 'Check & save my progress').click().run(timeout=30)
            next(b for b in app.button if b.label == 'Check & save my progress').click().run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(memory.record_quiz.call_count, 1)
        self.assertIs(type(memory.record_quiz.call_args.args[-1]), bool)

    def test_evaluation_loads_real_numbers_and_ignores_non_numeric_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'data/processed').mkdir(parents=True)
            (root / 'data/processed/evaluation_results.json').write_text(json.dumps({'metrics': {
                'precision_at_5': 0.8, 'recall_at_5': 0.7, 'citation_accuracy': 0.9,
                'groundedness': 'unmeasured', 'api_key': 'not-displayable'}}))
            with patch.object(self.ui, 'ROOT', root):
                values, filename = self.ui.evaluation_metrics()
        self.assertEqual(values['Precision@5'], 0.8)
        self.assertIsNone(values['Groundedness'])
        self.assertEqual(filename, 'evaluation_results.json')
        self.assertNotIn('api_key', values)

    def test_safe_trace_removes_credential_fields_but_keeps_token_counts(self):
        result = self.ui.safe_trace({'intent': 'concept', 'api_key': 'private',
            'plan': {'password': 'private', 'tools': ['BM25']}, 'usage': [{'prompt_tokens': 12, 'authorization': 'private'}]})
        self.assertNotIn('private', json.dumps(result))
        self.assertEqual(result['usage'][0]['prompt_tokens'], 12)

    def test_readable_citation_labels_preserve_mapping_and_unknown_references(self):
        citations = [{'chunk_id': 'chunk_one'}, {'chunk_id': 'chunk_two'}]
        self.assertEqual(self.ui.citation_labels('Evidence [chunk_two,chunk_one].', citations), 'Evidence [2, 1].')
        self.assertEqual(self.ui.citation_labels('Unknown [chunk_missing].', citations), 'Unknown [chunk_missing].')

    def test_compare_runs_five_methods_and_preserves_raw_baseline_order(self):
        service = self.ui.BackendService()
        agent = Mock()
        candidate = dict(json.loads((ROOT / 'data/processed/chunks.jsonl').read_text(encoding='utf-8').splitlines()[0]),
                         vector_score=0.8, bm25_score=3, hybrid_score=0.02, rerank_score=0.9)
        agent.tools.execute.return_value = {'candidates': [candidate], 'trace': {'rerank': {'status': 'success'}}}
        agent.tools.index.by_id = {candidate['chunk_id']: candidate}
        answer = sample_result()
        answer['trace']['scores'] = [{'candidates': [candidate]}]
        agent.run.return_value = answer
        service.agent = agent
        result = service.compare('RRF', 'Intermediate', 'learner')
        self.assertEqual([r['Method'] for r in result['outcomes']], ['Vector', 'BM25', 'Hybrid', 'Hybrid+Rerank', 'Agentic'])
        self.assertEqual(len(result['rows']), 5)
        self.assertEqual(agent.run.call_args.kwargs['level'], 'builder')
        self.assertTrue(agent.tools.execute.call_args_list[2].kwargs['defer_rerank'])


if __name__ == '__main__':
    unittest.main()
