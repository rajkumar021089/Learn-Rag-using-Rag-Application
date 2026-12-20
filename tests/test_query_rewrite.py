"""Structured rewrite, bounded fallback, configuration and scope regressions."""
import json
import unittest
from unittest.mock import Mock, patch
from src.query_rewrite import QueryRewriter, deterministic_rewrite, validate_rewrite


class QueryRewriteTests(unittest.TestCase):
    def routing(self, intent='definition'):
        return {'intent': intent, 'concepts': ['vectors'] if intent != 'out_of_scope' else []}

    def test_small_structured_call_preserves_original_and_records_usage(self):
        q = 'what is vector DB?'
        value = deterministic_rewrite(q, self.routing())
        client = Mock(last_usage={'total_tokens': 45, 'Authorization': 'private-sentinel'},
                      complete=Mock(return_value=value))
        rewrite = QueryRewriter(client).rewrite(q, self.routing())
        self.assertEqual(rewrite['status'], 'success')
        self.assertEqual(rewrite['original_question'], q)
        self.assertIn('HNSW', rewrite['retrieval_query'])
        self.assertEqual(client.complete.call_count, 1)
        self.assertEqual(client.complete.call_args.args[1], {'original_question': q})
        self.assertEqual(client.complete.call_args.kwargs['max_tokens'], 400)
        self.assertEqual(rewrite['usage'], {'total_tokens': 45})
        self.assertNotIn('private-sentinel', json.dumps(rewrite))

    def test_failure_and_invalid_json_fall_back_without_leaking_error_content(self):
        q = 'What is chunking?'
        for invalid in (None, {}, {'rewritten_query': 'x'},
                        {**deterministic_rewrite(q, self.routing()), 'expanded_terms': 'not a list'}):
            with self.subTest(invalid=invalid):
                client = Mock(last_usage={}, complete=Mock(return_value=invalid))
                result = QueryRewriter(client).rewrite(q, self.routing())
                self.assertEqual(result['status'], 'fallback')
                self.assertIn('overlap', result['expanded_terms'])
        client = Mock(last_usage={}, complete=Mock(side_effect=RuntimeError('private-sentinel')))
        result = QueryRewriter(client).rewrite(q, self.routing())
        self.assertEqual(result['status'], 'fallback')
        self.assertNotIn('private-sentinel', json.dumps(result))
        self.assertEqual(client.complete.call_count, 1)

    def test_out_of_corpus_cannot_be_rewritten_into_rag_even_by_successful_llm_response(self):
        q = 'What is the current weather in Kuwait?'
        value = deterministic_rewrite('what is vector DB?', self.routing())
        client = Mock(last_usage={}, complete=Mock(return_value=value))
        result = QueryRewriter(client).rewrite(q, self.routing('out_of_scope'))
        self.assertEqual(result['status'], 'fallback')
        self.assertEqual(result['retrieval_query'], q)
        self.assertEqual(result['expanded_terms'], [])
        self.assertEqual(result['intent'], 'out_of_scope')

    def test_required_vector_rrf_and_graph_expansions_are_available_offline(self):
        cases = [('what is vector DB?', ['embeddings', 'similarity index', 'HNSW', 'metadata filtering', 'Pinecone']),
                 ('What is RRF?', ['reciprocal rank fusion', 'hybrid search', 'BM25', 'dense ranking']),
                 ('What is GraphRAG?', ['graph RAG', 'entities', 'relationships', 'structured retrieval'])]
        for question, terms in cases:
            value = QueryRewriter().rewrite(question, self.routing())
            self.assertEqual(value['status'], 'fallback')
            self.assertTrue(set(terms) <= set(value['expanded_terms']))

    def test_sparse_llm_expansion_still_includes_required_topic_vocabulary(self):
        question = 'What is GraphRAG?'
        response = {'rewritten_query': 'Explain graph retrieval', 'expanded_terms': [],
                    'intent': 'definition', 'source_type_hint': None}
        client = Mock(last_usage={}, complete=Mock(return_value=response))
        result = QueryRewriter(client).rewrite(question, self.routing())
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['llm_output']['expanded_terms'], [])
        self.assertEqual(result['expansion_origin'], 'llm+required_topic_terms')
        self.assertTrue({'graph RAG', 'entities', 'relationships', 'structured retrieval'} <= set(result['expanded_terms']))
        self.assertIn('entities', result['retrieval_query'])

    def test_env_model_selection_has_bounded_single_transport_attempt(self):
        with patch.dict('os.environ', {'MISTRAL_API_KEY': 'private-sentinel',
                        'MISTRAL_LLM_MODEL': 'configured-default', 'QUERY_REWRITE_MODEL': 'configured-fast'}, clear=True):
            rewriter = QueryRewriter.from_env()
        self.assertEqual(rewriter.client.model, 'configured-fast')
        self.assertEqual(rewriter.client.transport.keywords, {'attempts': 1, 'timeout': 12})
        with patch.dict('os.environ', {}, clear=True):
            self.assertIsNone(QueryRewriter.from_env().client)


if __name__ == '__main__':
    unittest.main()
