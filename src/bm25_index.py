"""Small dependency-free BM25 index over the local, authoritative chunk store."""

from collections import Counter
import json
import math
from pathlib import Path
import re

from src.vector_store import metadata, source_type

SOURCE_TYPES = {'handout', 'glossary', 'transcript', 'live-chat'}
FILTER_FIELDS = {'source', 'source_type', 'topic', 'heading', 'page', 'level', 'parent_id'}


def tokenize(text):
    """Case-insensitive Unicode words; retains acronyms and chunk IDs."""
    return re.findall(r'\w+', text.casefold())


def validate_filters(filters):
    """Support flat equality, $eq, and $in consistently in BM25 and Pinecone."""
    if filters is None:
        return {}
    if not isinstance(filters, dict):
        raise ValueError('Metadata filters must be a dictionary')
    for field, condition in filters.items():
        if field not in FILTER_FIELDS:
            raise ValueError('Unsupported metadata filter field')
        values = [condition]
        if isinstance(condition, dict):
            if set(condition) == {'$eq'}:
                values = [condition['$eq']]
            elif set(condition) == {'$in'} and isinstance(condition['$in'], list) and condition['$in']:
                values = condition['$in']
            else:
                raise ValueError('Metadata filters support only equality, $eq, and nonempty $in')
        if any(not isinstance(v, (str, int, float, bool)) for v in values):
            raise ValueError('Metadata filter values must be scalar')
        if field == 'source_type' and any(v not in SOURCE_TYPES for v in values):
            raise ValueError('Unsupported source_type filter')
    return filters


def retrieval_eligible(chunk):
    """Edited evidence cannot use its old embedding until explicitly rebuilt."""
    return chunk.get('retrieval_status') != 'requires_reembedding'


def matches_filters(chunk, filters):
    if not retrieval_eligible(chunk):
        return False
    values = metadata(chunk)
    for key, condition in validate_filters(filters).items():
        actual = values[key]
        if isinstance(condition, dict):
            if '$eq' in condition and actual != condition['$eq']:
                return False
            if '$in' in condition and actual not in condition['$in']:
                return False
        elif actual != condition:
            return False
    return True


class BM25Index:
    def __init__(self, chunks, k1=1.5, b=0.75):
        if k1 <= 0 or not 0 <= b <= 1:
            raise ValueError('Invalid BM25 parameters')
        self.chunks = list(chunks)
        self.by_id = {c['chunk_id']: c for c in self.chunks}
        if not self.chunks or len(self.by_id) != len(self.chunks):
            raise ValueError('Chunk store must be nonempty with unique chunk IDs')
        for chunk in self.chunks:
            metadata(chunk)
            if not isinstance(chunk['text'], str) or not chunk['text'].strip():
                raise ValueError('Chunk text must be nonempty')
        self.k1, self.b = k1, b
        self.frequencies = [Counter(tokenize(' '.join(str(c.get(k, '')) for k in
                            ('chunk_id', 'source', 'topic', 'heading', 'text')))) for c in self.chunks]
        self.lengths = [sum(counts.values()) for counts in self.frequencies]
        self.average_length = sum(self.lengths) / len(self.lengths)
        document_frequency = Counter(term for counts in self.frequencies for term in counts)
        self.idf = {term: math.log(1 + (len(self.chunks) - count + 0.5) / (count + 0.5))
                    for term, count in document_frequency.items()}

    @classmethod
    def load(cls, path):
        return cls([json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()])

    def search(self, query, top_k=20, filters=None):
        if top_k < 1:
            raise ValueError('top_k must be positive')
        validate_filters(filters)
        terms = set(tokenize(query))
        hits = []
        for chunk, counts, length in zip(self.chunks, self.frequencies, self.lengths):
            if not matches_filters(chunk, filters):
                continue
            normalizer = self.k1 * (1 - self.b + self.b * length / self.average_length)
            score = sum(self.idf.get(term, 0) * counts[term] * (self.k1 + 1) /
                        (counts[term] + normalizer) for term in terms if counts[term])
            if score > 0:
                hits.append({'chunk_id': chunk['chunk_id'], 'bm25_score': score})
        return sorted(hits, key=lambda hit: (-hit['bm25_score'], hit['chunk_id']))[:top_k]
