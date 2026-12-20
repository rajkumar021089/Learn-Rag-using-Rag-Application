"""Serializable, credential-free agent trajectory helpers."""

import time
import uuid


def new_trace(question):
    return {'schema_version': 2, 'trace_id': str(uuid.uuid4()), 'intent': None, 'plan': [], 'tools_used': [],
            'queries': [question], 'candidate_counts': [], 'selected_chunk_ids': [],
            'scores': [], 'retry_reason': [], 'retries': 0, 'events': [], 'usage': [],
            'latency_ms': 0}


def event(trace, node, started, **details):
    trace['events'].append({'node': node, 'latency_ms': round((time.perf_counter() - started) * 1000, 2), **details})


def usage(trace, stage, details):
    if details:
        # Copy numeric token counts only, never arbitrary provider content.
        trace['usage'].append({'stage': stage, **{k: v for k, v in details.items()
            if k in ('prompt_tokens', 'completion_tokens', 'total_tokens') and type(v) is int and v >= 0}})


def embedding_preview(vector, query):
    """Coordinates returned by the embedder, never synthesized for display."""
    import math
    import re
    return {'query': query, 'tokenization': {'kind': 'word tokens (not provider tokenizer)',
            'tokens': re.findall(r"\w+|[^\w\s]", query, flags=re.UNICODE)},
            'embedding': {'first_32': vector[:32], 'dimension': len(vector),
                          'norm': math.sqrt(sum(v * v for v in vector)),
                          'origin': 'embedding cache/provider response'}}
