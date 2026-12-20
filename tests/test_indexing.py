import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from src.embeddings import Embeddings, ProviderError, request_json
from src.vector_store import VectorStore, metadata, source_type


def chunk(name='handout.pdf', identifier='one'):
    return dict(chunk_id=identifier, source=name, topic='RAG', heading='Heading', page=None,
                level='mixed', parent_id='parent', text='Some evidence')


class EmbeddingTests(unittest.TestCase):
    def test_batches_order_cache_and_content_invalidation(self):
        transport = Mock(side_effect=lambda url, headers, payload: {
            'data': [{'index': i, 'embedding': [1.0, 0.5]} for i in reversed(range(len(payload['input'])))],
            'usage': {'total_tokens': 10}})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'embeddings.jsonl'
            records = [dict(chunk_id=str(i), text=str(i)) for i in range(3)]
            first = Embeddings('secret', 'model', 2, path, 2, transport)
            self.assertEqual(len(first.embed(records)), 3)
            self.assertEqual(transport.call_count, 2)
            self.assertEqual(first.tokens, 20)
            second = Embeddings('', 'model', 2, path, 2, Mock())
            self.assertEqual(second.embed(records), [[1.0, 0.5]] * 3)
            second.transport.assert_not_called()
            self.assertEqual(second.tokens, 0)
            with self.assertRaises(ValueError):
                second.embed([dict(chunk_id='0', text='changed')])
            with self.assertRaises(ValueError):
                Embeddings('', 'other-model', 2, path).embed(records)

    def test_recover_incomplete_tail(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cache.jsonl'
            record = dict(chunk_id='one', text='text')
            transport = Mock(return_value={'data': [{'index': 0, 'embedding': [1, 2]}], 'usage': {'total_tokens': 4}})
            Embeddings('key', 'model', 2, path, transport=transport).embed([record])
            with path.open('a') as handle:
                handle.write('{"incomplete":')
            client = Embeddings('', 'model', 2, path)
            self.assertEqual(client.embed([record]), [[1, 2]])

    def test_invalid_vector_not_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cache.jsonl'
            transport = Mock(return_value={'data': [{'index': 0, 'embedding': [1]}], 'usage': {'total_tokens': 4}})
            with self.assertRaises(ValueError):
                Embeddings('key', 'model', 2, path, transport=transport).embed([chunk()])
            self.assertFalse(path.exists())

    @patch('src.embeddings.time.sleep')
    @patch('src.embeddings.urlopen')
    def test_transient_retry_and_sanitized_permanent_error(self, opener, sleep):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b'{"ok": true}'
        opener.side_effect = [HTTPError('https://example.com', 429, 'secret', {}, None), response]
        self.assertEqual(request_json('https://example.com', {}), {'ok': True})
        self.assertEqual(sleep.call_count, 1)
        opener.side_effect = HTTPError('https://example.com', 401, 'secret', {}, None)
        with self.assertRaises(ProviderError) as caught:
            request_json('https://example.com', {})
        self.assertNotIn('secret', str(caught.exception))

    @patch('src.embeddings.time.sleep')
    @patch('src.embeddings.urlopen')
    def test_retries_bounded(self, opener, sleep):
        opener.side_effect = HTTPError('https://example.com', 503, 'secret', {}, None)
        with self.assertRaises(ProviderError):
            request_json('https://example.com', {})
        self.assertEqual(opener.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch('src.embeddings.time.sleep')
    @patch('src.embeddings.urlopen')
    def test_network_denial_is_sanitized(self, opener, sleep):
        from urllib.error import URLError
        opener.side_effect = URLError(PermissionError(13, 'private-key prompt evidence'))
        with self.assertRaises(ProviderError) as caught:
            request_json('https://example.com/path?key=secret', {'Authorization': 'secret'})
        diagnostic = str(caught.exception)
        self.assertIn('endpoint_host=example.com', diagnostic)
        self.assertIn('error_type=PermissionError', diagnostic)
        self.assertNotIn('secret', diagnostic)
        self.assertNotIn('evidence', diagnostic)
        self.assertEqual(opener.call_count, 3)

    def test_invalid_retry_count_rejected(self):
        for attempts in (0, 4, -1):
            with self.assertRaises(ValueError):
                request_json('https://example.com', {}, attempts=attempts)


class VectorTests(unittest.TestCase):
    def store(self, transport):
        return VectorStore('secret', 'index', 2, 'namespace', 'aws', 'us-east-1', transport)

    def description(self, dimension=2):
        return dict(dimension=dimension, metric='cosine', spec={'serverless': {}}, status={'ready': True}, host='example.com')

    def test_existing_wrong_dimension_stops_without_create(self):
        transport = Mock(side_effect=[{'indexes': [{'name': 'index'}]}, self.description(3)])
        with self.assertRaisesRegex(ValueError, 'dimension 3'):
            self.store(transport).ensure_index()
        self.assertTrue(all(len(call.args) == 2 for call in transport.call_args_list))

    def test_create_only_if_absent(self):
        transport = Mock(side_effect=[{'indexes': []}, {}, self.description()])
        self.store(transport).ensure_index()
        self.assertEqual(transport.call_args_list[1].args[2]['spec'], {'serverless': {'cloud': 'aws', 'region': 'us-east-1'}})
        existing = Mock(side_effect=[{'indexes': [{'name': 'index'}]}, self.description()])
        self.store(existing).ensure_index()
        self.assertEqual(existing.call_count, 2)

    def test_metadata_types_no_text(self):
        for name, kind in [('Handout.pdf', 'handout'), ('live_chat_handout.pdf', 'live-chat'),
                           ('Glossary.pdf', 'glossary'), ('session-transcript.txt', 'transcript')]:
            self.assertEqual(source_type(chunk(name)), kind)
        self.assertEqual(metadata(chunk())['page'], '')
        self.assertNotIn('text', metadata(chunk()))
        with self.assertRaises(ValueError):
            source_type(chunk('unknown.txt'))

    def test_upsert_verify_and_query_namespace(self):
        record = chunk()
        transport = Mock(side_effect=[{'upsertedCount': 1},
            {'namespaces': {'namespace': {'vectorCount': 1}}},
            {'vectors': {'one': {'metadata': metadata(record)}}}, {'matches': []}])
        store = self.store(transport)
        store.host = 'https://example.com'
        store.upsert([record], [[1, 2]])
        self.assertEqual(store.verify([record])['handout_records'], 1)
        store.query([1, 2])
        self.assertEqual(transport.call_args_list[0].args[2]['namespace'], 'namespace')
        self.assertEqual(transport.call_args_list[-1].args[2]['namespace'], 'namespace')

    @patch('src.vector_store.time.sleep')
    def test_wrong_namespace_count_is_reported(self, sleep):
        store = self.store(Mock(return_value={'namespaces': {'namespace': {'vectorCount': 9}}}))
        store.host = 'https://example.com'
        with self.assertRaisesRegex(ValueError, 'expected 1, observed 9'):
            store.verify([chunk()], timeout=0)


if __name__ == '__main__':
    unittest.main()
