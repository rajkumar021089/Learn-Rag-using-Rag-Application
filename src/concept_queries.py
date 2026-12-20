"""Conservative expansion and score eligibility for simple concept definitions."""
import re

# Query vocabulary only; these strings are not answer evidence.
CONCEPTS = {
    'vectors': {'aliases': ('vectordb', 'vectordbs', 'vector db', 'vector dbs', 'vector database', 'vector databases'),
                'terms': 'vector database vector databases embeddings similarity search metadata index'},
    'hybrid': {'aliases': ('rrf', 'reciprocal rank fusion'),
               'terms': 'reciprocal rank fusion hybrid search BM25 dense ranking'},
    'graphrag': {'aliases': ('graphrag', 'graph rag'),
                 'terms': 'graph RAG entities relationships structured retrieval'},
    'chunking': {'aliases': ('chunking', 'chunk', 'chunks'),
                 'terms': 'chunking chunks splitting documents overlap retrieval context'},
    'embeddings': {'aliases': ('embedding', 'embeddings'),
                   'terms': 'embeddings embedding numerical vectors semantic similarity text representation'},
}


def short_concept(question):
    value = re.sub(r"\s+", ' ', question.casefold()).strip().rstrip('?.!').strip()
    value = re.sub(r'^(?:what (?:is|are)|describe|explain|define)\s+(?:a |an |the )?', '', value)
    return next((key for key, spec in CONCEPTS.items() if value in spec['aliases']), None)


def expand_query(question):
    key = short_concept(question)
    return question + ' ' + CONCEPTS[key]['terms'] if key else question


def evidence_threshold(question, chunk, standard):
    """Relax only verified-score eligibility for directly named curated concepts.

    The semantic coverage judge and answer audit remain mandatory. Merely
    mentioning a concept in a longer/unrelated question does not qualify.
    """
    key = short_concept(question)
    if not key or chunk.get('source_type') not in ('handout', 'glossary'):
        return standard
    normalize = lambda text: ' '.join(re.findall(r'\w+', text.casefold()))
    heading = normalize(chunk.get('heading', ''))
    text = normalize(chunk.get('text', ''))
    aliases = CONCEPTS[key]['aliases']
    matches = lambda value: any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', value) for alias in aliases)
    # OCR/flattened headings can omit a subsection title (notably RRF). A
    # definition sentence in the passage can establish direct concept coverage.
    definition = any(re.search(r'(?<!\w)' + re.escape(alias) +
        r'\s+(?:is|are|means|combines|stores|represents|splits|converts|uses)\b', text) for alias in aliases)
    if (matches(heading) and matches(text)) or definition:
        return min(standard, 0.20)
    return standard
