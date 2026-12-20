"""Heading/structure search without embeddings or external calls."""

import math

from src.bm25_index import matches_filters, tokenize, validate_filters
from src.hybrid import source_weight
from src.vector_store import source_type

STOP_WORDS = set('a an the is are was what why how if in on to of for and or vs with do does i me explain please'.split())


class HeadingSearch:
    def __init__(self, chunks):
        self.chunks = list(chunks)

    def search(self, query, top_k=10, filters=None):
        validate_filters(filters)
        terms = set(tokenize(query)) - STOP_WORDS
        hits = []
        for chunk in self.chunks:
            if not matches_filters(chunk, filters):
                continue
            heading = set(tokenize(chunk['heading'] + ' ' + chunk['topic']))
            overlap = terms & heading
            if overlap:
                score = len(overlap) / math.sqrt(max(1, len(heading)))
                hits.append({'chunk_id': chunk['chunk_id'], 'heading_score': score,
                             'weighted_score': score * source_weight(source_type(chunk), query)})
        return sorted(hits, key=lambda h: (-h['weighted_score'], h['chunk_id']))[:top_k]
