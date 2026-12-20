"""Presentation-only learning visuals. All corpus text is escaped before rendering."""
import base64
from html import escape
import json
import re
from pathlib import Path

EXPERIENCE_CSS = '''<style>
.stApp{background:radial-gradient(ellipse at 5% 0%,#dcf5e9 0,transparent 40%),radial-gradient(ellipse at 95% 20%,#fff3d6 0,transparent 35%),#fbfdfb}
html,body,[class*="stApp"]{font-size:17px;color:#123c34}
[data-testid="stMainBlockContainer"]{max-width:1500px;padding-top:2.5rem}
h1,h2,h3{font-weight:800!important}h3{font-size:1.4rem!important}
.lab-hero{padding:30px 0 24px;display:grid;grid-template-columns:1.05fr 1fr;gap:38px;align-items:center}
.lab-hero h1{font-size:clamp(34px,3.6vw,57px)!important;line-height:1.06!important;margin:18px 0;color:#123c34}
.lab-hero h1 em{font-style:normal;color:#087e71}.lab-hero p{font-size:19px;line-height:1.65;max-width:540px}
.lab-kicker{font-size:12px;letter-spacing:.17em;font-weight:800;color:#087063}.mentor-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.mentor-hero{position:relative;overflow:hidden;border:1px solid #cce7da;border-radius:28px;background:linear-gradient(145deg,#ffffffcc,#ddf3e8aa);backdrop-filter:blur(22px);box-shadow:0 18px 50px #145b3c12;animation:arrive .7s ease both}
.mentor-hero.gold{background:linear-gradient(145deg,#fff,#f8edd3);animation-delay:.15s}.mentor-hero img{width:100%;height:340px;object-fit:cover;object-position:50% 50%;display:block}.mentor-hero .mentor-copy{padding:16px 20px 20px}.mentor-copy strong{display:block;font-size:23px}.mentor-copy small{font-size:14px;color:#355f53}.mentor-number{position:absolute;top:14px;left:14px;background:#ffffffdf;padding:6px 10px;border-radius:30px;font-size:12px;font-weight:800;color:#087063}
.lab-promise{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}.lab-promise span{border:1px solid #cce7da;background:#ffffffc9;border-radius:40px;padding:8px 13px;font-size:13px;font-weight:700}
[data-baseweb="tab-list"]{gap:8px;background:#ffffffb8;border:1px solid #d4e9dd;border-radius:16px;padding:6px;box-shadow:0 5px 25px #145b3c08;overflow-x:auto}
button[data-baseweb="tab"]{font-size:15px;padding:13px 15px;border-radius:11px!important}button[data-baseweb="tab"][aria-selected="true"]{background:#e2f4eb;color:#075d51}
.st-key-question_card{background:#ffffffd9;border:1px solid #cce5d7;box-shadow:0 16px 45px #145b3c0c;border-radius:24px;padding:20px}
.st-key-concept_card,.st-key-builder_card,.st-key-example_card,.st-key-next_card,.st-key-quiz_card{box-shadow:0 12px 35px #145b3c0b;border-radius:22px;padding:20px;animation:arrive .6s ease}
[class*="st-key-mentor_portrait_"] img{border-radius:18px;object-position:50% 24%}
button{transition:transform .2s,box-shadow .2s!important}button:hover{transform:translateY(-2px);box-shadow:0 7px 20px #145b3c18}button:focus-visible{outline:3px solid #9a752e!important;outline-offset:3px}
.badge{margin:4px 3px 4px 0;font-size:13px;color:#075d51}.gold-badge{color:#73541b}
@keyframes arrive{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:850px){.lab-hero{grid-template-columns:1fr;gap:18px}.mentor-hero img{height:210px}.mentor-copy strong{font-size:19px}.lab-hero h1{font-size:38px!important}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>'''


def hero_html(root):
    cards = []
    for name, role, number, cls in [('Arvind','The builder coach','01','gold'),('Aishwarya','The concept teacher','02','')]:
        path = Path(root) / 'app/assets' / f'mini-{name.lower()}-3d.webp'
        image = f'<img src="data:image/webp;base64,{base64.b64encode(path.read_bytes()).decode()}" alt="Mini {name}, {role.lower()}">' if path.exists() else ''
        cards.append(f'<article class="mentor-hero {cls}"><span class="mentor-number">MENTOR {number}</span>{image}<div class="mentor-copy"><strong>Mini {name}</strong><small>{role}</small></div></article>')
    return '<section class="lab-hero"><div><div class="lab-kicker">THE RAG LEARNING EXPERIENCE</div><h1>Mini Arvind &amp;<br>Aishwarya <em>on RAG.</em></h1><p>Ask anything about RAG. Learn like a beginner, think like a builder. Watch your question become a grounded answer.</p><div class="lab-promise"><span>✦ Two mentor perspectives</span><span>↗ A visible evidence trail</span><span>✓ Corpus-grounded learning</span></div></div><div class="mentor-grid">'+''.join(cards)+'</div></section>'


def flow_html(question, result=None, chunks=()):
    """Replay one recorded attempt; never blend candidates across retries."""
    trace = (result or {}).get('trace') or {}
    rounds = trace.get('scores', [])
    final = rounds[-1] if rounds else {}
    attempt = final.get('attempt', trace.get('retries', 0))
    runs = [r for r in trace.get('retrieval_runs', []) if r.get('attempt') == attempt]
    fields = ('chunk_id', 'source', 'heading', 'page', 'vector_score', 'bm25_score',
              'rrf_score', 'source_weight', 'hybrid_score', 'rerank_score', 'source_type')
    def public(c):
        return {**{k: c[k] for k in fields if k in c},
                **({'snippet': c['text'][:600]} if isinstance(c.get('text'), str) else {})}
    citations = {c['chunk_id']: c for c in ((result or {}).get('answer') or {}).get('citations') or []}
    ranked = [{**citations.get(c['chunk_id'], {}), **c} for c in final.get('candidates', [])]
    # Legacy runs contain scores only. Do not join against a potentially changed corpus.
    ids = trace.get('selected_chunk_ids', [])
    selected = [c for key in ids[:5] for c in ranked if c['chunk_id'] == key]
    generations = [g for g in trace.get('generation_runs', []) if g.get('attempt') == attempt]
    plan = trace.get('plan', {})
    rewrite = trace.get('query_rewrite') or (plan.get('query_rewrite') if isinstance(plan, dict) else None)
    data = {'question': (result or {}).get('question', question), 'ready': result is not None,
            'refused': (result or {}).get('status') == 'refused',
            'failed': (result or {}).get('status') == 'error', 'attempt': attempt,
            'trace_id': trace.get('trace_id'),
            'rewrite': rewrite,
            'question_tokens': re.findall(r'\w+|[^\w\s]', (result or {}).get('question', question)), 'runs': [
                {'tool': r['tool'], 'query': r['query'], 'telemetry': {
                    k: r.get('telemetry', {})[k] for k in ('embedding', 'tokenization', 'pinecone_hits',
                    'bm25_hits', 'fusion_candidates', 'quarantined_chunk_ids') if k in r.get('telemetry', {})}} for r in runs],
            'chunks': [public(c) for c in selected], 'ranked': [public(c) for c in ranked],
            'candidates': [public(c) for c in final.get('input_candidates', [])],
            'rerank_scores': final.get('rerank_details', {}).get('scores', []),
            'context': generations[-1]['context'] if generations else None,
            'answer': (result or {}).get('answer') or {}}
    payload = json.dumps(data, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return Path(__file__).with_name('rag_flow.html').read_text(encoding='utf-8').replace('__PAYLOAD__', payload)
