import json
from pathlib import Path
import tempfile
import unittest

from src.chunking import (SCHEMA, Unit, chunk_units, deduplicate, document_units,
                          read_ocr, read_transcript, token_count, TOKEN)


class ChunkingTests(unittest.TestCase):
    def fixture(self, count=1900):
        return " ".join(f"word{i}" for i in range(count))

    def test_metadata_bounds_and_determinism(self):
        units = [Unit(self.fixture(), "Retrieval", 3)]
        chunks, parents = chunk_units(units, "source.pdf", "RAG")
        self.assertEqual(chunks, chunk_units(units, "source.pdf", "RAG")[0])
        for chunk in chunks:
            self.assertTrue(SCHEMA <= chunk.keys())
            self.assertEqual(chunk["page"], 3)
            self.assertEqual(chunk["pages"], [3])
            self.assertEqual(chunk["token_count"], token_count(chunk["text"]))
            self.assertLessEqual(chunk["token_count"], 800)
            self.assertGreaterEqual(chunk["token_count"], 500)
            self.assertIn(chunk["parent_id"], {p["parent_id"] for p in parents})

    def test_pdf_and_transcript_overlap(self):
        for transcript, overlap, maximum in [(False, 100, 800), (True, 80, 700)]:
            chunks, _ = chunk_units([Unit(self.fixture(), "RAG")], "source", "RAG", transcript=transcript)
            for left, right in zip(chunks, chunks[1:]):
                self.assertEqual(TOKEN.findall(left["text"])[-overlap:], TOKEN.findall(right["text"])[:overlap])
                self.assertLessEqual(right["token_count"], maximum)

    def test_rule_condition_example_kept_together(self):
        text = "POLICY RULES\n\nReimburse monitors.\n\nCondition: approval required.\n\nExample: approved purchase."
        units = document_units(text, 2, "Policy")
        self.assertEqual(len(units), 1)
        chunks, _ = chunk_units(units, "policy.pdf", "Policy")
        self.assertIn("Condition: approval", chunks[0]["text"])
        self.assertIn("Example: approved", chunks[0]["text"])
        self.assertIn("POLICY RULES", chunks[0]["heading"])

    def test_ocr_markers_and_missing_page_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "ocr.txt"
            path.write_text("--- PAGE 1 ---\nFirst page.\n--- PAGE 2 ---\nSecond page.", encoding="utf-8")
            self.assertEqual([u.page for u in read_ocr(path, "RAG")], [1, 2])
            path.write_text("--- PAGE 1 ---\nFirst.\n--- PAGE 3 ---\nThird.", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_ocr(path, "RAG")

    def test_transcript_question_answer_and_timestamp(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "session.txt"
            path.write_text("Jane Doe\nWhat is RAG?\n00:01:00\nJohn Smith\nRetrieval with evidence.\n00:01:10", encoding="utf-8")
            units = read_transcript(path, "Session 1")
            self.assertEqual(len(units), 1)
            chunks, _ = chunk_units(units, "session.txt", "Session 1", transcript=True)
            self.assertIsNone(chunks[0]["page"])
            self.assertEqual(chunks[0]["start_time"], "00:01:00")
            self.assertEqual(chunks[0]["end_time"], "00:01:10")
            self.assertEqual(chunks[0]["speakers"], ["Jane Doe", "John Smith"])
            self.assertIn("Retrieval with evidence.", chunks[0]["text"])

    def test_rule_group_not_cut_just_to_meet_minimum(self):
        units = [Unit(self.fixture(480), "Rules", 1),
                 Unit(" ".join(f"other{i}" for i in range(480)), "Rules", 1)]
        chunks, _ = chunk_units(units, "rules.pdf", "Policy")
        self.assertTrue(chunks[0]["text"].endswith("word479"))
        self.assertFalse(chunks[0]["forced_split"])

    def test_last_short_section_merges_with_previous_parent(self):
        units = [Unit(self.fixture(550), "First", 1), Unit(self.fixture(50), "Final", 2)]
        chunks, parents = chunk_units(units, "source.pdf", "RAG")
        self.assertEqual(len(parents), 1)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0]["pages"], [1, 2])

    def test_near_dedup_preserves_origins(self):
        chunks, _ = chunk_units([Unit(self.fixture(600), "RAG", 1)], "first.pdf", "RAG")
        other, _ = chunk_units([Unit(self.fixture(599) + " changed", "RAG", 2)], "second.pdf", "RAG")
        kept, removed = deduplicate(chunks + other)
        self.assertEqual(len(kept), 1)
        self.assertEqual(len(removed), 1)
        self.assertEqual(kept[0]["duplicate_origins"][0]["source"], "second.pdf")

    def test_generated_corpus_metadata(self):
        path = Path(__file__).resolve().parents[1] / "data/processed/chunks.jsonl"
        if not path.exists():
            self.skipTest("Generate corpus with scripts/chunk_corpus.py first")
        chunks = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        parents = {p["parent_id"] for p in map(json.loads, path.with_name("parents.jsonl").read_text(encoding="utf-8").splitlines())}
        self.assertEqual(len({c["source"] for c in chunks}), 18)
        self.assertEqual(len({c["chunk_id"] for c in chunks}), len(chunks))
        for chunk in chunks:
            self.assertTrue(SCHEMA <= chunk.keys())
            self.assertTrue(chunk["text"].strip())
            self.assertNotEqual(chunk["source"].casefold(), "project.pdf")
            self.assertEqual(token_count(chunk["text"]), chunk["token_count"])
            self.assertIn(chunk["parent_id"], parents)
            self.assertLessEqual(chunk["token_count"], 700 if chunk["page"] is None else 800)
            if chunk["page"] is not None:
                self.assertEqual(chunk["page"], min(chunk["pages"]))
                self.assertGreater(chunk["page"], 0)

    def test_real_corpus_overlap_within_parent(self):
        path = Path(__file__).resolve().parents[1] / "data/processed/chunks.jsonl"
        if not path.exists():
            self.skipTest("Generate corpus first")
        groups = {}
        for chunk in map(json.loads, path.read_text(encoding="utf-8").splitlines()):
            groups.setdefault(chunk["parent_id"], []).append(chunk)
        checked = 0
        for siblings in groups.values():
            for left, right in zip(siblings, siblings[1:]):
                overlap = 80 if left["page"] is None else 100
                self.assertEqual(TOKEN.findall(left["text"])[-overlap:], TOKEN.findall(right["text"])[:overlap])
                checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
