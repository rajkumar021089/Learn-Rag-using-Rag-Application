"""Safety and provenance checks for the custom animated presentation."""
import json
from pathlib import Path
import unittest
from app.experience import flow_html, hero_html

ROOT = Path(__file__).resolve().parents[1]

class ExperienceTests(unittest.TestCase):
    def payload(self, html):
        return json.loads(html.split('const d=', 1)[1].split(';\nconst names=', 1)[0])

    def test_untrusted_question_and_answer_cannot_close_script(self):
        attack = '</script><script>alert("untrusted")</script>'
        result = {'answer': {'aishwarya_concept': attack}, 'trace': {}}
        html = flow_html(attack, result)
        self.assertNotIn(attack, html)
        self.assertEqual(html.count('</script>'), 1)
        self.assertEqual(self.payload(html)['question'], attack)
        self.assertEqual(self.payload(html)['answer']['aishwarya_concept'], attack)

    def test_legacy_trace_never_borrows_current_corpus(self):
        chunk = {'chunk_id': 'one', 'source': 'changed.pdf', 'text': 'Changed corpus'}
        result = {'trace': {'selected_chunk_ids': ['one'],
                  'scores': [{'candidates': [{'chunk_id': 'one', 'rerank_score': .81}]}]}}
        data = self.payload(flow_html('RRF?', result, [chunk]))
        self.assertNotIn('source', data['chunks'][0])
        self.assertEqual(data['chunks'][0]['rerank_score'], .81)
        self.assertEqual(data['runs'], [])
        self.assertIsNone(data['context'])

    def test_replay_uses_final_attempt_snapshots_only(self):
        c = {'chunk_id': 'one', 'source': 'snapshot.pdf', 'heading': 'RRF',
             'page': 3, 'text': 'Recorded evidence', 'rrf_score': .02,
             'source_weight': 1.2, 'hybrid_score': .024, 'rerank_score': .81}
        result = {'question': 'Actual question', 'trace': {'selected_chunk_ids': ['one'],
            'scores': [{'attempt': 1, 'input_candidates': [c], 'candidates': [c]}],
            'retrieval_runs': [{'attempt': 0, 'tool': 'vector', 'query': 'old', 'telemetry': {}},
                {'attempt': 1, 'tool': 'hybrid+rerank', 'query': 'actual', 'telemetry':
                    {'embedding': {'first_32': [.1, -.2], 'norm': .2236, 'dimension': 2},
                     'pinecone_hits': [{'chunk_id': 'one', 'vector_score': .7}]}}],
            'generation_runs': [{'attempt': 1, 'context': [c]}]}}
        data = self.payload(flow_html('Wrong pending question', result))
        self.assertEqual(data['question'], 'Actual question')
        self.assertEqual(len(data['runs']), 1)
        self.assertEqual(data['chunks'][0]['snippet'], 'Recorded evidence')
        self.assertEqual(data['chunks'][0]['source_weight'], 1.2)
        self.assertEqual(data['runs'][0]['telemetry']['embedding']['first_32'], [.1, -.2])
        self.assertEqual(data['context'], [c])

    def test_embedding_preview_keeps_real_coordinates_and_full_norm(self):
        from src.trace import embedding_preview
        vector = [3., 4.] + [0.] * 30 + [12.]
        preview = embedding_preview(vector, 'RRF works?')
        self.assertEqual(preview['embedding']['first_32'], vector[:32])
        self.assertEqual(preview['embedding']['norm'], 13.)
        self.assertEqual(preview['embedding']['dimension'], 33)
        self.assertEqual(preview['tokenization']['tokens'], ['RRF', 'works', '?'])
        self.assertIn('not provider tokenizer', preview['tokenization']['kind'])

    def test_recorded_rewrite_is_escaped_and_not_inferred_for_legacy_runs(self):
        rewrite = {'original_question': 'vector DB?', 'rewritten_query': '</script>',
                   'expanded_terms': ['embeddings'], 'retrieval_query': 'Explain vector database embeddings',
                   'status': 'success', 'intent': 'definition', 'source_type_hint': 'handout'}
        result = {'question': 'vector DB?', 'trace': {'query_rewrite': rewrite}}
        html = flow_html('pending question', result)
        self.assertEqual(self.payload(html)['rewrite'], rewrite)
        self.assertEqual(html.count('</script>'), 1)
        self.assertIsNone(self.payload(flow_html('legacy', {'trace': {}}))['rewrite'])

    def test_hero_and_replay_keep_brand_and_controls(self):
        hero = hero_html(ROOT)
        self.assertNotIn('datumdo', hero.lower())
        self.assertIn('Mini Arvind', hero)
        self.assertIn('Mini Aishwarya', hero)
        html = flow_html('What is RAG?')
        for control in ('id="play"', 'id="replay"', 'id="speed"', 'id="next"', 'prefers-reduced-motion'):
            self.assertIn(control, html)

if __name__ == '__main__':
    unittest.main()
