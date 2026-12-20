"""Reproduce bracketed source-vector failures without live calls or draft logging."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import Mock
from src.generation import (Generator, GenerationValidationError, inline_references,
                            numeric_details, validate_answer)
from src.self_check import SelfChecker

ROOT = Path(__file__).resolve().parents[1]


class ValidationDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chunks = [json.loads(line) for line in (ROOT / 'data/processed/chunks.jsonl').read_text(encoding='utf-8').splitlines()]
        cls.chunk = next(c for c in chunks if c['chunk_id'] == 'chunk_07f50c1c8f42d65e7ab7')
        cls.reference = '[' + cls.chunk['chunk_id'] + ']'
        cls.vector = '[0.12, -0.34, 0.08, ...]'
        assert cls.vector in cls.chunk['text']

    def draft(self):
        ref = self.reference
        return {'aishwarya_concept': 'A vector database stores and indexes embeddings for similarity search. ' + ref,
            'arvind_builder': 'Keep the embedding, original text and metadata connected. ' + ref,
            'example': 'Source example (fictional record): ' + self.vector + '. ' + ref,
            'next_concept': 'Metadata', 'quiz_question': 'What does a vector database store and index?',
            'confidence': 'high', 'citations': [{'chunk_id': self.chunk['chunk_id']}]}

    def generator(self, draft):
        return Generator(Mock(last_usage={}, complete=Mock(return_value=draft)))

    def test_source_vector_passes_with_real_citation_and_grounding_audit(self):
        generator = self.generator(self.draft())
        answer = generator.generate('what is vector DB?', [self.chunk])
        self.assertEqual(inline_references(answer['example']), [self.chunk['chunk_id']])
        self.assertEqual(answer['citations'][0]['source'], self.chunk['source'])
        validate_answer(answer, [self.chunk])
        self.assertEqual(generator.last_trace['answer_structure']['text_fields']['example']['numeric_array_count'], 1)
        checker = SelfChecker(Mock(last_usage={}, complete=Mock(return_value={'supported': True, 'unsupported_fields': []})))
        self.assertTrue(checker.answer('what is vector DB?', answer, [self.chunk])['supported'])

    def test_array_numbers_still_require_cited_evidence(self):
        draft = self.draft()
        draft['example'] = 'Source example: [90123.4,-56789.0,...] ' + self.reference
        generator = self.generator(draft)
        with self.assertRaises(GenerationValidationError) as caught:
            generator.generate('what is vector DB?', [self.chunk])
        self.assertEqual(caught.exception.code, 'unsupported_numeric_claim')
        self.assertEqual(generator.last_trace['validation_category'], 'groundedness')
        self.assertEqual(generator.last_trace['failing_fields'], ['example'])

    def test_array_alone_never_counts_as_a_citation(self):
        draft = self.draft()
        draft['example'] = self.vector
        generator = self.generator(draft)
        with self.assertRaises(GenerationValidationError) as caught:
            generator.generate('what is vector DB?', [self.chunk])
        self.assertEqual(caught.exception.code, 'missing_inline_citations')
        self.assertEqual(generator.last_trace['failing_fields'], ['example'])

    def test_unknown_ids_and_malformed_arrays_still_fail(self):
        for value, code in [('[0.12,-0.34,0.08,...] [unknown]', 'unknown_inline_citation'),
                            ('[0.12, private-placeholder, ...] ' + self.reference, 'invalid_inline_citation_syntax')]:
            with self.subTest(code=code):
                draft = self.draft()
                draft['example'] = value
                generator = self.generator(draft)
                with self.assertRaises(GenerationValidationError) as caught:
                    generator.generate('what is vector DB?', [self.chunk])
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(generator.last_trace['validation_category'], 'citation')
                self.assertEqual(generator.last_trace['failing_fields'], ['example'])
                self.assertNotIn('private-placeholder', json.dumps(generator.last_trace))

    def test_schema_failure_logs_only_structure_never_values_or_unknown_names(self):
        draft = self.draft()
        sentinel = 'sensitive-value-must-never-be-logged'
        draft['aishwarya_concept'] = sentinel
        draft['private_auth_token'] = sentinel
        draft['example'] = 42
        generator = self.generator(draft)
        with self.assertLogs('src.generation', level='WARNING') as logs:
            with self.assertRaises(GenerationValidationError):
                generator.generate('what is vector DB?', [self.chunk])
        diagnostic = generator.last_trace
        self.assertEqual(diagnostic['validation_category'], 'schema')
        self.assertEqual(diagnostic['failing_fields'], ['example'])
        self.assertEqual(diagnostic['answer_structure']['unexpected_field_count'], 1)
        self.assertEqual(diagnostic['answer_structure']['text_fields']['example']['type'], 'number')
        serialized = json.dumps(diagnostic) + '\n'.join(logs.output)
        self.assertNotIn(sentinel, serialized)
        self.assertNotIn('private_auth_token', serialized)
        self.assertNotIn(self.chunk['text'], serialized)

    def test_groundedness_rejection_logs_exact_field_without_draft_text(self):
        answer = self.generator(self.draft()).generate('what is vector DB?', [self.chunk])
        checker = SelfChecker(Mock(last_usage={}, complete=Mock(return_value={'supported': False, 'unsupported_fields': ['example']})))
        with self.assertLogs('src.generation', level='WARNING') as logs:
            result = checker.answer('what is vector DB?', answer, [self.chunk])
        self.assertFalse(result['supported'])
        self.assertEqual(result['validation']['validation_category'], 'groundedness')
        self.assertEqual(result['validation']['failing_fields'], ['example'])
        self.assertNotIn(answer['example'], '\n'.join(logs.output))

    def test_compact_vectors_and_grouped_citations_remain_distinct(self):
        text = '[0.12,-0.34,0.08,...] [c1, c2]'
        self.assertEqual(inline_references(text), ['c1', 'c2'])
        self.assertEqual(numeric_details('[1,2]'), numeric_details('[1, 2]'))
        self.assertEqual(numeric_details(self.vector), {'0.12', '0.34', '0.08'})

    def test_missing_schema_field_is_named_without_exposing_answer(self):
        draft = self.draft()
        del draft['arvind_builder']
        generator = self.generator(draft)
        with self.assertRaises(GenerationValidationError):
            generator.generate('what is vector DB?', [self.chunk])
        self.assertEqual(generator.last_trace['failing_fields'], ['arvind_builder'])
        self.assertEqual(generator.last_trace['validation_category'], 'schema')


if __name__ == '__main__':
    unittest.main()
