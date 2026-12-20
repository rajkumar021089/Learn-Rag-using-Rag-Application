"""Evidence edits must not silently reuse stale indexed embeddings."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from src.bm25_index import BM25Index, matches_filters
from src.graphrag import ConceptGraph, build_graph
from src.retrieval import Retriever
from src.tools import Toolset
from src.vectorless import HeadingSearch


def chunk(identifier, text):
    return {'chunk_id': identifier, 'source': 'learning.pdf', 'topic': 'RAG',
            'heading': text, 'page': 1, 'parent_id': 'parent', 'level': 'beginner', 'text': text}


class QuarantineTests(unittest.TestCase):
    def setUp(self):
        self.edited = dict(chunk('edited', 'UnavailableExactTerm'), retrieval_status='requires_reembedding')
        self.active = chunk('active', 'Embeddings represent semantic similarity')
        self.index = BM25Index([self.edited, self.active])
        self.embedder = Mock(tokens=0, cache_hits=0, embed=Mock(return_value=[[1., 0.]]))
        self.store = Mock(namespace='test', query=Mock(return_value=[
            {'id': 'edited', 'score': .9}, {'id': 'active', 'score': .8}]))
        self.ranker = Mock()
        self.retriever = Retriever(self.index, self.embedder, self.store, self.ranker)

    def test_lexical_and_heading_routes_exclude_edited_evidence(self):
        self.assertFalse(matches_filters(self.edited, {}))
        self.assertEqual(self.index.search('UnavailableExactTerm'), [])
        self.assertEqual(HeadingSearch(self.index.chunks).search('UnavailableExactTerm'), [])
        self.assertTrue(self.index.search('embeddings'))

    def test_hybrid_skips_only_explicitly_quarantined_known_ids(self):
        result = self.retriever.retrieve('embeddings', rerank=False)
        self.assertEqual(result['trace']['quarantined_chunk_ids'], ['edited'])
        self.assertEqual([c['chunk_id'] for c in result['ranked_candidates']], ['active'])
        self.store.query.return_value = [{'id': 'unknown', 'score': .9}]
        with self.assertRaises(ValueError):
            self.retriever.retrieve('embeddings', rerank=False)

    def test_agent_tools_do_not_materialize_quarantined_source(self):
        with tempfile.TemporaryDirectory() as directory:
            graph = ConceptGraph(build_graph(self.index, Path(directory) / 'graph.json'), self.index)
            tools = Toolset(self.retriever, graph, Mock())
            result = tools.execute('vector', 'embeddings')
            self.assertEqual(result['trace']['quarantined_chunk_ids'], ['edited'])
            self.assertEqual([c['chunk_id'] for c in result['candidates']], ['active'])
            self.assertEqual(tools.materialize([{'chunk_id': 'edited'}], 'UnavailableExactTerm'), [])


if __name__ == '__main__':
    unittest.main()
