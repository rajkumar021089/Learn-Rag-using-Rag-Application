"""Deterministic intent routing; evidence checks decide answerability."""

import re

from src.bm25_index import tokenize
from src.concept_queries import short_concept


def route(question, graph):
    words = set(tokenize(question))
    concepts = graph.match(question)
    concept = short_concept(question)
    if concept and concept in graph.nodes and concept not in concepts:
        concepts.append(concept)
    if words & {'quiz', 'test', 'practice'}:
        intent = 'quiz'
    elif not concepts:
        intent = 'out_of_scope'
    elif words & {'path', 'prerequisite', 'prerequisites', 'dependencies'} or 'learn next' in question.lower():
        intent = 'concept_path'
    elif words & {'vs', 'versus', 'compare', 'comparison', 'difference'}:
        intent = 'comparison'
    elif words & {'debug', 'error', 'failing', 'broken'}:
        intent = 'debugging'
    elif words & {'evaluate', 'evaluation', 'precision', 'recall', 'ndcg'}:
        intent = 'evaluation'
    elif re.search(r'\b(RRF|BM25|HNSW|ANN|nDCG)\b', question, re.IGNORECASE):
        intent = 'exact_term'
    elif words & {'implement', 'build', 'configure', 'steps'}:
        intent = 'implementation'
    elif concept or question.lower().startswith(('what is', 'define', 'definition')):
        intent = 'definition'
    else:
        intent = 'concept_explanation'
    return {'intent': intent, 'concepts': concepts}
