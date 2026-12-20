"""Invalidate cached backend objects after local Python source changes."""
import importlib
from pathlib import Path
import sys
import threading

LOCK = threading.RLock()
ROOT = Path(__file__).resolve().parents[1]
MODULES = ('embeddings', 'vector_store', 'bm25_index', 'concept_queries', 'hybrid',
    'rerank', 'generation', 'query_rewrite', 'graphrag', 'vectorless', 'agent_router',
    'agent_planner', 'self_check', 'memory', 'tools', 'trace', 'retrieval', 'agent_loop')


def backend_revision():
    return tuple((p.name, p.stat().st_mtime_ns, p.stat().st_size)
                 for p in sorted((ROOT / 'src').glob('*.py')))


def fresh_agent(root):
    with LOCK:
        module = importlib.import_module('src.agent_loop')
        if getattr(module, 'BACKEND_REVISION', None) != backend_revision():
            importlib.invalidate_caches()
            for name in MODULES:
                key = 'src.' + name
                if key in sys.modules:
                    importlib.reload(sys.modules[key])
            module = sys.modules['src.agent_loop']
        return module.from_env(root)
