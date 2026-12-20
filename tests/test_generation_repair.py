"""Generation failure regression: real corpus, controlled provider responses."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from src.agent_loop import Agent
from src.bm25_index import BM25Index
from src.generation import Generator, GenerationValidationError, hydrate_citations
from src.graphrag import ConceptGraph
from src.memory import Memory
from src.retrieval import Retriever
from src.self_check import SelfChecker
from src.tools import Toolset

ROOT = Path(__file__).resolve().parents[1]


class GenerationRepairTests(unittest.TestCase):
    def setUp(self):
        self.index = BM25Index.load(ROOT / 'data/processed/chunks.jsonl')
        self.calls = []
        self.drafts = 0
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

    def agent(self, always_invalid=False, rewriter=None, coverage_supported=True):
        embedder = Mock(tokens=0, cache_hits=0, embed=Mock(return_value=[[1., 0.]]))
        store = Mock(namespace='test', query=Mock(return_value=[]))
        ranker = Mock(last_trace={'status': 'success'})
        ranker.rerank.side_effect = lambda query, candidates, top_k: [dict(c, rerank_score=.9) for c in candidates[:top_k]]
        retriever = Retriever(self.index, embedder, store, ranker)
        memory = Memory(Path(self.directory.name) / 'test.db')
        graph = ConceptGraph.load(ROOT / 'data/processed/concept_graph.json', self.index)
        def complete(system, payload, schema, name, **kwargs):
            self.calls.append((name, payload))
            if name == 'evidence_coverage':
                return {'supported': coverage_supported, 'chunk_ids': [c['chunk_id'] for c in payload['evidence']] if coverage_supported else []}
            if name == 'grounding_audit':
                return {'supported': True, 'unsupported_fields': []}
            self.drafts += 1
            c = payload['evidence'][0]
            # A verbatim corpus excerpt, with exact selected-ID references.
            text = c['text'][:180] + ' [' + c['chunk_id'] + ']'
            draft = {'aishwarya_concept': text, 'arvind_builder': text, 'example': text,
                'next_concept': 'Embeddings', 'quiz_question': 'What does this passage describe?',
                'confidence': 'medium', 'citations': [{'chunk_id': c['chunk_id']}]}
            if self.drafts == 1 or always_invalid:
                draft['example'] = 'Missing reference in this controlled invalid response.'
            return draft
        client = Mock(last_usage={}, complete=Mock(side_effect=complete))
        return Agent(Toolset(retriever, graph, memory), Generator(client), SelfChecker(client), memory,
                     engine='state-machine', rewriter=rewriter)

    def test_vector_db_generation_failure_is_repaired_with_feedback_and_exact_citations(self):
        result = self.agent().run('what is vector DB?')
        self.assertEqual(result['status'], 'answered')
        self.assertEqual(result['trace']['retries'], 1)
        generations = result['trace']['generation_runs']
        self.assertEqual(generations[0]['validation_code'], 'missing_inline_citations')
        self.assertEqual(generations[0]['validation']['failing_fields'], ['example'])
        self.assertEqual(generations[0]['validation']['validation_category'], 'citation')
        self.assertEqual(generations[1]['status'], 'success')
        payloads = [p for name, p in self.calls if name == 'mentor_answer']
        self.assertEqual(payloads[1]['previous_validation_error'], 'missing_inline_citations')
        self.assertEqual(payloads[1]['previous_failing_fields'], ['example'])
        self.assertTrue(result['answer']['citations'])
        for c in result['answer']['citations']:
            actual = self.index.by_id[c['chunk_id']]
            self.assertEqual(c, {k: actual[k] for k in ('source', 'heading', 'page', 'chunk_id')})

    def test_generation_validation_failure_is_not_reported_as_insufficient_evidence(self):
        result = self.agent(always_invalid=True).run('what is vector DB?')
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['trace']['failure_stage'], 'generation')
        self.assertEqual(result['trace']['retries'], 2)
        self.assertEqual(self.drafts, 3)
        self.assertIn('evidence was found', result['answer']['aishwarya_concept'])
        self.assertEqual(result['answer']['citations'], [])
        self.assertNotIn('insufficient evidence', result['answer']['aishwarya_concept'])

    def test_ui_distinguishes_saved_generation_failure_from_evidence_refusal(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import patch
        import app.streamlit_app as ui
        ui.st.cache_resource.clear()
        result = self.agent(always_invalid=True).run('what is vector DB?')
        # Reproduce the old stored result: generic refusal with a generation failure trace.
        result['status'] = 'refused'
        from src.generation import refusal
        result['answer'] = refusal()
        backend = Mock(run=Mock(return_value=result))
        with patch('src.agent_loop.from_env', return_value=backend):
            app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py')).run(timeout=30)
            app.text_area(key='ask_question').input('what is vector DB?')
            next(b for b in app.button if b.label.startswith('Ask the mentors')).click().run(timeout=30)
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any('evidence was found' in e.value for e in app.warning))
        self.assertFalse(any('insufficient evidence' in e.value for e in app.warning))
        self.assertFalse(any('Evidence checked' in e.value for e in app.markdown))

    def test_llm_rewrite_concepts_supported_and_original_question_reaches_generation(self):
        from src.query_rewrite import QueryRewriter, deterministic_rewrite
        for question in ('what is vector DB?', 'What is chunking?', 'Explain embeddings'):
            with self.subTest(question=question):
                self.drafts = 1  # This test exercises valid generation, not draft repair.
                self.calls = []
                response = deterministic_rewrite(question, {'intent': 'definition'})
                rewrite_client = Mock(last_usage={}, complete=Mock(return_value=response))
                result = self.agent(rewriter=QueryRewriter(rewrite_client)).run(question)
                self.assertEqual(result['status'], 'answered')
                self.assertEqual(result['trace']['query_rewrite']['status'], 'success')
                self.assertEqual(result['trace']['query_rewrite']['original_question'], question)
                actual_query = result['trace']['query_rewrite']['retrieval_query']
                self.assertTrue(all(r['query'] == actual_query for r in result['trace']['retrieval_runs']))
                self.assertTrue(all(p['question'] == question for name, p in self.calls
                                    if name in ('mentor_answer', 'evidence_coverage', 'grounding_audit')))
                self.assertEqual(rewrite_client.complete.call_count, 1)
                selected = set(result['trace']['selected_chunk_ids'])
                self.assertTrue(all(c['chunk_id'] in selected for c in result['answer']['citations']))

    def test_out_of_corpus_is_refused_after_llm_rewrite_without_generation(self):
        from src.query_rewrite import QueryRewriter, deterministic_rewrite
        question = 'What is the current weather in Kuwait?'
        value = deterministic_rewrite(question, {'intent': 'out_of_scope'})
        rewrite_client = Mock(last_usage={}, complete=Mock(return_value=value))
        result = self.agent(rewriter=QueryRewriter(rewrite_client), coverage_supported=False).run(question)
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['evidence_status'], 'insufficient_evidence')
        self.assertEqual(result['trace']['selected_chunk_ids'], [])
        self.assertNotIn('mentor_answer', [name for name, _ in self.calls])
        self.assertEqual(result['trace']['retries'], 0)
        self.assertEqual(result['trace']['query_rewrite']['retrieval_query'], question)

    def test_all_eight_questions_supported_or_refused_with_llm_and_fallback_rewrite(self):
        from src.query_rewrite import QueryRewriter, deterministic_rewrite
        from src.agent_router import route
        cases = [('what is vector DB?', 'answered'), ('What is RRF?', 'answered'),
            ('What is GraphRAG?', 'answered'), ('What is chunking?', 'answered'),
            ('Explain embeddings', 'answered'), ('hybrid search vs reranking', 'answered'),
            ('Why use RAG if context window is huge?', 'answered'), ('What is the current weather in Kuwait?', 'refused')]
        for mode in ('llm', 'fallback'):
            for question, expected in cases:
                with self.subTest(mode=mode, question=question):
                    self.drafts, self.calls = 1, []
                    agent = self.agent(coverage_supported=expected == 'answered')
                    routing = route(question, agent.tools.graph)
                    value = deterministic_rewrite(question, routing)
                    client = Mock(last_usage={}, complete=Mock(return_value=value))
                    if mode == 'fallback':
                        client.complete.side_effect = RuntimeError('private-sentinel')
                    agent.rewriter = QueryRewriter(client)
                    result = agent.run(question)
                    self.assertEqual(result['status'], expected)
                    self.assertEqual(result['trace']['query_rewrite']['original_question'], question)
                    self.assertEqual(result['trace']['query_rewrite']['status'], 'success' if mode == 'llm' else 'fallback')
                    self.assertEqual(client.complete.call_count, 1)
                    if expected == 'answered':
                        self.assertTrue(result['answer']['citations'])
                        selected = set(result['trace']['selected_chunk_ids'])
                        self.assertTrue(all(c['chunk_id'] in selected for c in result['answer']['citations']))
                        self.assertTrue(all(p['question'] == question for name, p in self.calls
                            if name in ('mentor_answer', 'evidence_coverage', 'grounding_audit')))
                    else:
                        self.assertEqual(result['evidence_status'], 'insufficient_evidence')
                        self.assertEqual(result['answer']['citations'], [])
                        self.assertNotIn('mentor_answer', [name for name, _ in self.calls])

    def test_grounding_rejection_adds_safe_feedback_to_next_generation(self):
        agent = self.agent()
        self.drafts = 1
        original_complete = agent.generator.client.complete.side_effect
        audit_count = 0
        def complete(system, payload, schema, name, **kwargs):
            nonlocal audit_count
            if name == 'grounding_audit':
                audit_count += 1
                if audit_count == 1:
                    return {'supported': False, 'unsupported_fields': ['example']}
            return original_complete(system, payload, schema, name, **kwargs)
        agent.generator.client.complete.side_effect = complete
        result = agent.run('What is GraphRAG?')
        self.assertEqual(result['status'], 'answered')
        payloads = [payload for name, payload in self.calls if name == 'mentor_answer']
        self.assertEqual(payloads[1]['previous_validation_error'], 'grounding_audit_failed')
        self.assertIn('verbatim source excerpt', payloads[1]['answer_scope'])

    def test_citation_hydration_uses_canonical_metadata_but_rejects_unknown_ids(self):
        c = next(iter(self.index.by_id.values()))
        draft = {'citations': [{'chunk_id': c['chunk_id'], 'heading': 'uncanonical model copy'}]}
        result = hydrate_citations(draft, [c])
        self.assertEqual(result['citations'][0]['heading'], c['heading'])
        with self.assertRaises(ValueError):
            hydrate_citations({'citations': [{'chunk_id': 'unknown'}]}, [c])
        with self.assertRaises(ValueError):
            hydrate_citations({'citations': [], 'example': 'Unknown claim [unknown]'}, [c])


if __name__ == '__main__':
    unittest.main()
