import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock

from src.agent_loop import Agent, NODES
from src.agent_planner import plan
from src.agent_router import route
from src.bm25_index import BM25Index
from src.generation import ChatClient, Generator, UnsupportedNumericClaim, complete_citations, refusal, validate_answer
from src.graphrag import ConceptGraph, EDGE_TYPES, TOPICS, build_graph
from src.memory import Memory
from src.rerank import Reranker
from src.self_check import SelfChecker
from src.tools import Toolset
from src.vectorless import HeadingSearch


def evidence(identifier='c1', kind='handout'):
    return {'chunk_id': identifier, 'source': 'RAG-' + identifier + '.pdf', 'source_type': kind,
            'topic': 'Chunking and hybrid RAG', 'heading': 'Chunking overlap and hybrid search',
            'page': 1, 'parent_id': 'p1', 'level': 'beginner',
            'text': 'RAG retrieves relevant evidence. Chunk overlap preserves boundary context. '
                    'Hybrid search combines lexical and vector retrieval. Reranking reorders candidates. '
                    'Context engineering selects evidence within a context window.',
            'vector_score': 0.8, 'bm25_score': 3, 'hybrid_score': 0.03, 'rerank_score': 0.9}


def answer_for(chunk):
    reference = '[' + chunk['chunk_id'] + ']'
    return {'aishwarya_concept': 'Overlap preserves boundary context. ' + reference,
            'arvind_builder': 'Keep overlapping context between chunks. ' + reference,
            'example': 'An overlapping boundary keeps related text together. ' + reference,
            'citations': [{k: chunk[k] for k in ['source', 'heading', 'page', 'chunk_id']}],
            'next_concept': 'Chunking', 'quiz_question': 'Why preserve boundary context?', 'confidence': 'medium'}


def response(result):
    return {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(result)}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15}}


class AgentFixture(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.memory = Memory(self.root / 'app.db')
        self.index = BM25Index([evidence(), evidence('c2', 'glossary')])
        self.graph = ConceptGraph(build_graph(self.index, self.root / 'graph.json'), self.index)

    def make_agent(self, supported=True, audit=True, engine='state-machine', ranker_fails=False):
        self.calls = []
        def provider(url, headers, body):
            name = body['response_format']['json_schema']['name']
            payload = json.loads(body['messages'][1]['content'])
            self.calls.append(name)
            if name == 'evidence_scores':
                if ranker_fails:
                    raise RuntimeError('private-provider-key')
                value = {'scores': [{'chunk_id': c['chunk_id'], 'score': 0.9 if supported else 0}
                                     for c in payload['documents']]}
            elif name == 'evidence_coverage':
                value = {'supported': supported, 'chunk_ids': [c['chunk_id'] for c in payload['evidence']] if supported else []}
            elif name == 'mentor_answer':
                value = answer_for(payload['evidence'][0])
            else:
                value = {'supported': audit, 'unsupported_fields': [] if audit else ['arvind_builder']}
            return response(value)
        retriever = Mock()
        retriever.bm25 = self.index
        retriever.retrieve.return_value = {'ranked_candidates': [evidence(), evidence('c2', 'glossary')],
                                          'trace': {'vector_candidates': 2, 'bm25_candidates': 2, 'query_tokens_embedded': 0}}
        retriever.reranker = Reranker('private-provider-key', 'model', provider)
        retriever.embedder = Mock(tokens=0, cache_hits=0)
        retriever.embedder.embed.return_value = [[1, 0]]
        retriever.vector_store.query.return_value = [{'id': 'c1', 'score': 0.8}]
        client = ChatClient('mistral', 'model', 'private-provider-key', provider)
        tools = Toolset(retriever, self.graph, self.memory)
        return Agent(tools, Generator(client), SelfChecker(client), self.memory, engine=engine)


class GenerationTests(unittest.TestCase):
    def test_citations_must_match_canonical_evidence_and_have_inline_references(self):
        original = answer_for(evidence())
        self.assertEqual(validate_answer(original, [evidence()]), original)
        wrong = answer_for(evidence())
        wrong['citations'][0]['page'] = 999
        with self.assertRaises(ValueError):
            validate_answer(wrong, [evidence()])
        wrong = answer_for(evidence())
        wrong['example'] = 'Uncited unsupported example'
        with self.assertRaises(ValueError):
            validate_answer(wrong, [evidence()])

    def test_unselected_inline_id_and_duplicate_citations_rejected(self):
        wrong = answer_for(evidence())
        wrong['example'] += ' [unknown]'
        with self.assertRaises(ValueError):
            validate_answer(wrong, [evidence()])
        wrong = answer_for(evidence())
        wrong['citations'] *= 2
        with self.assertRaises(ValueError):
            validate_answer(wrong, [evidence()])

    def test_empty_evidence_refuses_without_model_call(self):
        client = Mock()
        self.assertEqual(Generator(client).generate('out_of_corpus', []), refusal())
        client.complete.assert_not_called()

    def test_missing_citation_entry_can_only_be_completed_from_selected_inline_id(self):
        first, second = evidence(), evidence('c2')
        draft = answer_for(first)
        draft['example'] = 'Boundary context remains available. [c2]'
        completed = complete_citations(draft, [first, second])
        self.assertEqual(len(completed['citations']), 2)
        validate_answer(completed, [first, second])
        with self.assertRaises(ValueError):
            complete_citations(draft, [first])

    def test_grouped_inline_citations_validate_each_selected_id(self):
        first, second = evidence(), evidence('c2')
        draft = answer_for(first)
        draft['aishwarya_concept'] = 'Overlap preserves related context. [c1, c2]'
        completed = complete_citations(draft, [first, second])
        validate_answer(completed, [first, second])
        draft['aishwarya_concept'] = 'Unsupported. [c1, unknown]'
        with self.assertRaises(ValueError):
            complete_citations(draft, [first, second])

    def test_numeric_details_require_support_in_the_field_citation(self):
        first, second = evidence(), evidence('c2')
        second['text'] += ' A starting point is 512 tokens with 10-15% overlap.'
        draft = answer_for(first)
        draft['example'] = 'A 100-page document. [c1]'
        with self.assertRaises(UnsupportedNumericClaim):
            validate_answer(draft, [first, second])
        draft['example'] = 'Use 512 tokens. [c1]'
        with self.assertRaises(UnsupportedNumericClaim):
            validate_answer(draft, [first, second])
        draft['example'] = 'Use 512 tokens. [c2]'
        validate_answer(complete_citations(draft, [first, second]), [first, second])

    def test_step_numbering_and_explicit_question_premise_are_allowed(self):
        draft = answer_for(evidence())
        draft['arvind_builder'] = '1) Retrieve evidence. 2) Keep context. [c1]'
        draft['example'] = 'If the context window is 1 million tokens, still select evidence. [c1]'
        validate_answer(draft, [evidence()], question='Why RAG if context window 1M?')

    def test_source_ordinals_support_equivalent_chunk_labels(self):
        selected = evidence()
        selected['text'] += ' The first chunk shares its last lines with the second chunk.'
        draft = answer_for(selected)
        draft['aishwarya_concept'] = 'Picture chunk 1 sharing boundary lines with chunk 2. [c1]'
        validate_answer(draft, [selected])

    def test_both_chat_providers_use_configured_endpoint_and_structured_output(self):
        for provider in ('mistral', 'openrouter'):
            transport = Mock(return_value=response({'supported': True}))
            client = ChatClient(provider, 'configured-model', 'private', transport)
            self.assertEqual(client.complete('system', {'question': 'data'}, {'type': 'object'}, 'test'), {'supported': True})
            self.assertEqual(transport.call_args.args[0], ChatClient.ENDPOINTS[provider])
            self.assertEqual(transport.call_args.args[2]['model'], 'configured-model')
            self.assertEqual(transport.call_args.args[2]['response_format']['type'], 'json_schema')

    def test_self_check_fails_closed_on_provider_failure(self):
        client = Mock(last_usage={}, complete=Mock(side_effect=RuntimeError('private-key')))
        checker = SelfChecker(client)
        verdict = checker.evidence('RAG', [evidence()])
        self.assertFalse(verdict['supported'])
        self.assertNotIn('private-key', json.dumps(verdict))


class GraphAndToolTests(AgentFixture):
    def test_all_week2_topics_edge_types_and_valid_chunk_pointers(self):
        self.assertEqual(len(self.graph.nodes), len(TOPICS))
        self.assertEqual({e['type'] for e in self.graph.graph['edges']}, EDGE_TYPES)
        self.assertTrue(all(set(n['chunk_ids']) <= set(self.index.by_id) for n in self.graph.graph['nodes']))
        self.assertEqual(set(self.graph.match('Hybrid vs reranking')), {'hybrid', 'reranking'})

    def test_vectorless_is_heading_search_and_honors_filters(self):
        headings = HeadingSearch(self.index.chunks)
        hits = headings.search('chunking overlap', filters={'source_type': 'glossary'})
        self.assertEqual([h['chunk_id'] for h in hits], ['c2'])
        self.assertEqual(headings.search('weather forecast'), [])

    def test_all_allowlisted_tools_and_glossary_filter(self):
        agent = self.make_agent()
        for name in Toolset.NAMES:
            result = agent.tools.execute(name, 'chunking overlap')
            self.assertIn('candidates', result)
        self.assertEqual(agent.tools.execute('glossary', 'chunking')['candidates'][0]['source_type'], 'glossary')
        self.assertEqual(agent.tools.execute('glossary', 'chunking', filters={'source_type': 'handout'})['candidates'], [])
        with self.assertRaises(ValueError):
            agent.tools.execute('shell', 'anything')

    def test_planner_handles_comparison_exact_term_and_out_of_scope(self):
        for query, expected in [('Hybrid vs reranking', 'comparison'), ('What is RRF?', 'exact_term'),
                                ('What is the current weather in Kuwait?', 'out_of_scope')]:
            routing = route(query, self.graph)
            self.assertEqual(routing['intent'], expected)
            strategy = plan(query, routing, self.graph)
            self.assertEqual(strategy['max_retries'], 2)
            self.assertTrue(set(strategy['tools']) <= Toolset.NAMES)

    def test_graph_navigation_filters_do_not_leak_other_source_types(self):
        results = self.graph.search('chunking', filters={'source_type': 'glossary'})
        self.assertTrue(all(self.index.by_id[h['chunk_id']]['source_type'] == 'glossary' for h in results['hits']))


class MemoryTests(AgentFixture):
    def test_quiz_and_weakness_persistence_with_bound_parameters(self):
        learner = "learner'); DROP TABLE conversations; --"
        self.memory.record_quiz(learner, 'chunking', 'why overlap?', 'wrong', False)
        self.assertEqual(self.memory.weak_topics(learner)[0]['weakness'], 1)
        self.memory.record_quiz(learner, 'chunking', 'why overlap?', 'correct', True)
        self.assertEqual(self.memory.weak_topics(learner), [])
        with self.memory.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM quiz_results').fetchone()[0], 2)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM conversations').fetchone()[0], 0)

    def test_user_weakness_is_not_inferred_from_provider_failures(self):
        self.make_agent(ranker_fails=True).run('Why chunking overlap?')
        self.assertEqual(self.memory.weak_topics('local'), [])


class AgentTests(AgentFixture):
    def test_happy_path_all_nodes_trace_and_atomic_persistence(self):
        result = self.make_agent().run('Why chunking overlap?')
        self.assertEqual(result['status'], 'answered')
        self.assertEqual([e['node'] for e in result['trace']['events']], list(NODES))
        self.assertEqual(result['trace']['retries'], 0)
        self.assertTrue(result['trace']['selected_chunk_ids'])
        self.assertNotIn('private-provider-key', json.dumps(result))
        with self.memory.connection() as db:
            trace = json.loads(db.execute('SELECT trace_json FROM traces').fetchone()[0])
            self.assertEqual(trace['events'][-1]['node'], 'reflect')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM conversations').fetchone()[0], 1)

    def test_out_of_corpus_refuses_after_evidence_check_without_generating(self):
        result = self.make_agent(supported=False).run('What is the current weather in Kuwait?')
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['answer']['citations'], [])
        self.assertEqual(result['trace']['selected_chunk_ids'], [])
        self.assertNotIn('mentor_answer', self.calls)
        self.assertEqual(result['trace']['retries'], 0)

    def test_failed_rerank_gets_two_retries_then_refusal(self):
        result = self.make_agent(ranker_fails=True).run('Why chunking overlap?')
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['trace']['retries'], 2)
        self.assertEqual(self.calls.count('evidence_scores'), 3)
        self.assertNotIn('mentor_answer', self.calls)

    def test_unsupported_generated_claims_never_released(self):
        result = self.make_agent(audit=False).run('Why chunking overlap?')
        self.assertEqual(result['status'], 'refused')
        self.assertEqual(result['trace']['retries'], 2)
        self.assertEqual(result['answer'], refusal())
        self.assertEqual(self.calls.count('mentor_answer'), 3)

    def test_retrieval_node_defers_rerank_until_named_node(self):
        agent = self.make_agent()
        agent.run('Why RAG with a context window?')
        self.assertFalse(agent.tools.retriever.retrieve.call_args.kwargs['rerank'])
        self.assertEqual(self.calls.count('evidence_scores'), 1)

    def test_quiz_uses_recorded_weak_topic_for_retrieval_not_factual_evidence(self):
        self.memory.mark_weak('learner', 'chunking overlap')
        agent = self.make_agent()
        result = agent.run('Quiz my weak topics', learner_id='learner')
        self.assertEqual(result['trace']['learning_focus'], 'chunking overlap')
        self.assertIn('chunking overlap', agent.tools.retriever.retrieve.call_args.args[0])
        self.assertTrue(all(c['chunk_id'] in self.index.by_id for c in result['answer']['citations']))

    def test_langgraph_matches_state_machine_nodes_and_retry_ceiling(self):
        try:
            import langgraph.graph
        except ImportError:
            self.skipTest('LangGraph unavailable; state-machine tests cover fallback')
        result = self.make_agent(engine='langgraph').run('Why chunking overlap?')
        self.assertEqual(result['trace']['engine'], 'langgraph')
        self.assertEqual(result['status'], 'answered')
        self.assertEqual([e['node'] for e in result['trace']['events']], list(NODES))
        result = self.make_agent(engine='langgraph', audit=False).run('Why chunking overlap?')
        self.assertEqual(result['trace']['retries'], 2)
        self.assertEqual(result['status'], 'refused')


if __name__ == '__main__':
    unittest.main()
