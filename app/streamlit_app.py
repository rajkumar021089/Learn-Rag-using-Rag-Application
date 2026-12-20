"""Streamlit presentation layer. Importing this module makes no provider calls.

Run: python -m streamlit run app/streamlit_app.py
"""

from collections import Counter
from html import escape
import json
import logging
import math
import os
from pathlib import Path
import re
import sys
import threading
import time
import traceback
import uuid

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.experience import hero_html, flow_html, EXPERIENCE_CSS
from src.runtime import backend_revision, fresh_agent
TABS = ['Ask Mentors', 'Animated RAG Flow', 'Concept Map', 'Compare Lab', 'Quiz Room', 'Evaluation', 'Source Library']
LEVELS = {'Beginner': 'beginner', 'Intermediate': 'builder', 'Builder': 'builder'}
STEPS = ['Route', 'Plan', 'Retrieve', 'Rerank', 'Self-check', 'Generate', 'Reflect']
MENTORS = {'Aishwarya': ('mini-aishwarya-3d.webp', 'AA', 'The concept teacher'),
           'Arvind': ('mini-arvind-3d.webp', 'AR', 'The builder coach')}
CSS = '''
<style>
:root { --ink:#163d36; --teal:#087e71; --gold:#c4a15c; }
.stApp { background:#fafbf8; color:var(--ink); }
[data-testid="stMainBlockContainer"] { max-width:1440px; padding:4.25rem 2.8rem 4rem; }
[data-testid="stSidebar"] { background:#fff; border-right:1px solid #e2ebe5; }
h1,h2,h3 { color:#163d36; letter-spacing:-.035em; }
h1 { font-size:2.7rem !important; line-height:1.12 !important; }
h3 { font-size:1.2rem !important; }
.eyebrow { color:#087e71; font-size:.7rem; letter-spacing:.19em; font-weight:800; margin-bottom:12px; }
.brand { font-size:1.25rem; font-weight:800; color:#087e71; letter-spacing:-.04em; }
.brand span { color:#c4a15c; }
.hero-note { color:#5f766e; font-size:1.04rem; max-width:640px; line-height:1.6; }
.hero-companions { border:1px solid #d9e9df; background:linear-gradient(130deg,#edf7f1,#fffdf5);
 border-radius:22px; padding:22px 26px; margin:8px 0 20px; }
.companions { display:flex; align-items:center; gap:17px; }
.avatar { width:58px; height:58px; border-radius:50%; background:#d4eee3; color:#116859;
 display:flex; align-items:center; justify-content:center; font-size:18px; font-weight:800; flex-shrink:0; }
.avatar.gold { background:#f4ead1; color:#80602b; }
[class*="st-key-mentor_portrait_"] img { border-radius:18px; aspect-ratio:1; object-fit:cover; }
.badge { background:#e8f5ee; color:#13735d; border:1px solid #cfe9dc; border-radius:30px;
 padding:5px 11px; display:inline-block; font-size:12px; font-weight:650; }
.gold-badge { background:#fbf4e2; color:#80602b; border-color:#efdfb6; }
.subtle { color:#62786f; font-size:.85rem; }
.welcome { text-align:center; padding:28px 16px; color:#62786f; }
.welcome strong { display:block; color:#163d36; font-size:1.25rem; margin-bottom:8px; }
.st-key-question_card, .st-key-concept_card, .st-key-builder_card, .st-key-example_card,
.st-key-next_card, .st-key-quiz_card { background:#fff; border-radius:18px; padding:12px; }
.st-key-concept_card { border-top:3px solid #68bda0; }
.st-key-builder_card { border-top:3px solid #d1b271; }
[data-testid="stMetric"] { background:#fff; border:1px solid #e1ebe3; border-radius:15px; padding:12px 16px; }
[data-testid="stMetricValue"] { color:#13735d; font-size:1.7rem; }
[data-baseweb="tab-list"] { gap:22px; border-bottom:1px solid #e0e9e2; margin:16px 0 24px; }
button[data-baseweb="tab"] { color:#657b72; font-size:.85rem; padding-bottom:16px; }
button[data-baseweb="tab"][aria-selected="true"] { color:#087e71; font-weight:750; }
[data-baseweb="tab-highlight"] { background:#087e71; }
button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {
 background:#087e71; border-color:#087e71; color:white; border-radius:10px; }
button { border-radius:10px !important; }
textarea { background:#fff !important; }
[data-testid="stCaptionContainer"] { color:#657b72; }
.footer { margin-top:28px; border-top:1px solid #e0e9e2; padding-top:16px; color:#82938b; font-size:12px; }
@media(max-width:750px) { [data-testid="stMainBlockContainer"] { padding:4.25rem 1rem 2rem; } h1 { font-size:2rem !important; } }
</style>
'''


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def local_chunks():
    try:
        return [json.loads(line) for line in (ROOT / 'data/processed/chunks.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    except (OSError, ValueError):
        return []


def manifest_rows():
    """Read the inventory table, without displaying historical manifest notes."""
    try:
        text = (ROOT / 'data/corpus_manifest.md').read_text(encoding='utf-8')
    except OSError:
        return []
    table = text.split('## Inventory', 1)[-1].split('## Summary', 1)[0]
    rows = []
    for line in table.splitlines():
        fields = [value.strip() for value in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(fields) >= 7 and fields[5] == 'Included':
            rows.append({'Source': fields[0], 'Type': fields[1], 'Topic': fields[2],
                         'OCR needed': fields[3], 'OCR': fields[4]})
    return rows


def mentor_asset(name):
    path = ROOT / 'app/assets' / MENTORS[name][0]
    return path if path.is_file() else None


def portrait(name, compact=False):
    asset = mentor_asset(name)
    if asset:
        with st.container(key='mentor_portrait_' + name + ('_compact' if compact else '')):
            st.image(str(asset), width=140 if compact else 320, alt=f'Mini {name}, {MENTORS[name][2].lower()}')
    else:
        cls = 'avatar gold' if name == 'Arvind' else 'avatar'
        st.markdown(f'<div class="{cls}">{MENTORS[name][1]}</div>', unsafe_allow_html=True)


def report_ask_error(error):
    """Log stack locations without locals, redacting configured credentials."""
    details = ''.join(traceback.format_exception(type(error), error, error.__traceback__))
    for key, value in os.environ.items():
        if value and re.search(r'key|token|password|secret|credential', key, re.I):
            details = details.replace(value, '[REDACTED]')
    details = re.sub(r'(?i)(bearer\s+)[^\s\"\']+', r'\1[REDACTED]', details)
    logging.getLogger(__name__).error('Ask Mentors backend failure\n%s', details)
    from src.embeddings import ProviderError
    # ProviderError is the transport's explicitly sanitized public diagnostic.
    if isinstance(error, ProviderError):
        st.warning(f'Answer withheld. {type(error).__name__}: {error}')
    else:
        st.warning(f'Answer withheld. {type(error).__name__}: Please retry; see the terminal diagnostic if this persists.')


class BackendService:
    """Serialize shared backend state/cache access across browser sessions."""
    def __init__(self):
        self.lock = threading.RLock()
        self.agent = None

    def get_agent(self):
        if self.agent is None:
            self.agent = fresh_agent(ROOT)
        return self.agent

    def ask(self, question, level, learner_id):
        with self.lock:
            return self.get_agent().run(question, learner_id=learner_id, level=LEVELS[level])

    def compare(self, query, level, learner_id, progress=None):
        with self.lock:
            agent = self.get_agent()
            rows, outcomes, agent_result = [], [], None
            for method in ('Vector', 'BM25', 'Hybrid', 'Hybrid+Rerank', 'Agentic'):
                if progress:
                    progress(method)
                started = time.perf_counter()
                try:
                    if method == 'Agentic':
                        agent_result = agent.run(query, learner_id=learner_id, level=LEVELS[level])
                        selected = agent_result['trace']['selected_chunk_ids']
                        scores = {c['chunk_id']: c for round_ in agent_result['trace']['scores'] for c in round_['candidates']}
                        candidates = [{**agent.tools.index.by_id[key], **scores.get(key, {})} for key in selected]
                        status, score_field = agent_result['status'], 'rerank_score'
                    else:
                        name = {'Vector': 'vector', 'BM25': 'BM25', 'Hybrid': 'hybrid+rerank',
                                'Hybrid+Rerank': 'hybrid+rerank'}[method]
                        result = agent.tools.execute(name, query, learner_id=learner_id, defer_rerank=method == 'Hybrid')
                        candidates = result['candidates']
                        score_field = {'Vector': 'vector_score', 'BM25': 'bm25_score',
                                       'Hybrid': 'hybrid_score', 'Hybrid+Rerank': 'rerank_score'}[method]
                        status = 'complete'
                        if method == 'Hybrid+Rerank' and result['trace'].get('rerank', {}).get('status') == 'fallback':
                            status, score_field = 'hybrid fallback', 'hybrid_score'
                        if method in ('Vector', 'BM25'):
                            candidates = sorted(candidates, key=lambda c: -(c.get(score_field) or 0))
                    for rank, candidate in enumerate(candidates[:5], 1):
                        rows.append({'Method': method, 'Rank': rank, 'Source': candidate['source'],
                            'Heading': candidate['heading'].replace('\n', ' '), 'Page': candidate.get('page'),
                            'Score': candidate.get(score_field), 'Score type': score_field,
                            'Vector': candidate.get('vector_score'), 'BM25': candidate.get('bm25_score'),
                            'Hybrid': candidate.get('hybrid_score'), 'Rerank': candidate.get('rerank_score'),
                            'Chunk ID': candidate['chunk_id']})
                    outcomes.append({'Method': method, 'Status': status, 'Top results': min(len(candidates), 5),
                                     'Seconds': round(time.perf_counter() - started, 2)})
                except Exception:
                    outcomes.append({'Method': method, 'Status': 'unavailable', 'Top results': 0,
                                     'Seconds': round(time.perf_counter() - started, 2)})
            return {'query': query, 'rows': rows, 'outcomes': outcomes, 'agent_result': agent_result}


@st.cache_resource(show_spinner=False, max_entries=2)
def _cached_backend_service(revision):
    return BackendService()


def backend_service():
    return _cached_backend_service(backend_revision())


def safe_trace(trace):
    allowed = {'intent', 'plan', 'tools_used', 'queries', 'candidate_counts', 'selected_chunk_ids',
               'scores', 'retry_reason', 'retries', 'latency_ms', 'events', 'engine', 'self_checks', 'reflections', 'usage', 'retrieval_runs', 'generation_runs', 'failure_stage', 'query_rewrite', 'schema_version', 'evidence_status'}
    def clean(value):
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items() if not re.search(
                r'api[_-]?key|authorization|password|secret|credential|access_token|refresh_token', k, re.I)}
        if isinstance(value, list):
            return [clean(v) for v in value]
        return value
    return clean({key: value for key, value in trace.items() if key in allowed})


def set_question(question):
    st.session_state['ask_question'] = question


def preview_answer():
    report = read_json(ROOT / 'data/processed/agent_report.json', [])
    for result in report if isinstance(report, list) else []:
        if result.get('status') == 'answered' and 'hybrid' in result.get('question', '').lower():
            st.session_state['last_result'] = result
            st.session_state['result_origin'] = 'Recorded backend verification — not a new model call'
            st.session_state['ask_question'] = result['question']
            return True
    return False


def load_latest_run():
    """Read the most recent persisted run without invoking a provider."""
    import sqlite3
    path = ROOT / 'data/app.db'
    try:
        with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
            row = db.execute("SELECT c.question,c.answer_json,c.status,t.trace_json FROM conversations c JOIN traces t ON t.conversation_id=c.id ORDER BY c.created_at DESC,c.rowid DESC LIMIT 1").fetchone()
        if row:
            st.session_state['last_result'] = {'question': row[0], 'answer': json.loads(row[1]),
                'status': row[2], 'trace': json.loads(row[3])}
            st.session_state['result_origin'] = 'Latest persisted run - recorded replay'
            st.session_state['ask_question'] = row[0]
    except (sqlite3.Error, OSError, ValueError):
        st.warning('Latest recorded run is unavailable.')


def citation_labels(text, citations):
    """Present backend references as stable passage numbers without changing IDs."""
    labels = {c['chunk_id']: str(i) for i, c in enumerate(citations, 1)}
    def replace(match):
        references = re.split(r'[\s,;]+', match.group(1).strip())
        if references and all(key in labels for key in references):
            return '[' + ', '.join(dict.fromkeys(labels[key] for key in references)) + ']'
        return match.group(0)
    return re.sub(r'\[([^\[\]\n]+)\]', replace, text)


def presentable_result(result):
    """Keep withheld/legacy results safe across every eagerly rendered tab."""
    if not isinstance(result, dict):
        return None
    from src.generation import refusal, generation_failure, TEXT_FIELDS
    trace = result.get('trace') if isinstance(result.get('trace'), dict) else {}
    answer = result.get('answer')
    valid_answer = (isinstance(answer, dict) and all(isinstance(answer.get(k), str) for k in TEXT_FIELDS)
                    and isinstance(answer.get('citations'), list) and isinstance(answer.get('confidence'), str))
    reflections = trace.get('reflections') or []
    failed = (result.get('status') == 'error' or trace.get('failure_stage') == 'generation' or
              bool(reflections and str(reflections[-1].get('reason', '')).startswith('generation_failed:')))
    status = result.get('status')
    if not valid_answer or failed:
        answer = generation_failure() if failed or status == 'answered' else refusal()
        status = 'refused'
    # Trace snapshots may come from older versions; missing trace values must not crash a refusal.
    trace = dict(trace)
    for field in ('scores', 'retrieval_runs', 'generation_runs', 'selected_chunk_ids', 'events',
                  'tools_used', 'candidate_counts', 'queries', 'self_checks', 'reflections'):
        if not isinstance(trace.get(field), list):
            trace[field] = []
    return {**result, 'question': str(result.get('question') or ''), 'answer': answer,
            'status': status, 'trace': trace}


def show_answer(result, mentor):
    from src.generation import refusal
    answer = result.get('answer') or refusal()
    reflections = result.get('trace', {}).get('reflections', [])
    generation_failed = (result.get('status') == 'error' or bool(reflections and
        str(reflections[-1].get('reason', '')).startswith('generation_failed:')))
    if generation_failed:
        from src.generation import generation_failure
        answer = generation_failure()
        st.caption('Evidence found - answer generation failed')
        st.warning(answer['aishwarya_concept'])
        st.info(answer['arvind_builder'])
        return
    st.caption(st.session_state.get('result_origin', 'Your latest answer'))
    if result.get('status') in ('refused', 'error'):
        st.warning(answer['aishwarya_concept'])
        st.info(answer['arvind_builder'])
        return
    st.markdown(f'<span class="badge">Evidence checked</span> <span class="badge gold-badge">{escape(str(answer.get("confidence", ""))).title()} confidence</span>', unsafe_allow_html=True)
    columns = st.columns(2) if mentor == 'Both' else [st.container()]
    names = ['Aishwarya', 'Arvind'] if mentor == 'Both' else [mentor]
    for column, name in zip(columns, names):
        with column:
            with st.container(border=True, key='concept_card' if name == 'Aishwarya' else 'builder_card'):
                head = st.columns([1, 4])
                with head[0]:
                    portrait(name, compact=True)
                with head[1]:
                    st.markdown(f'### Mini {name}')
                    st.caption(MENTORS[name][2])
                st.markdown(citation_labels(answer['aishwarya_concept' if name == 'Aishwarya' else 'arvind_builder'], answer['citations']))
    with st.container(border=True, key='example_card'):
        st.markdown('### Make it real')
        st.markdown(citation_labels(answer['example'], answer['citations']))
    chips = ''.join(f'<span class="badge">[{i}] {escape(c["heading"].replace(chr(10), " "))} &middot; p. {escape(str(c.get("page") or "section"))}</span> ' for i, c in enumerate(answer.get('citations', []), 1))
    st.markdown(chips, unsafe_allow_html=True)
    with st.expander(f"Evidence & citations · {len(answer.get('citations', []))} passages", expanded=False):
        for number, citation in enumerate(answer.get('citations', []), 1):
            st.markdown(f"**[{number}] " + citation['source'] + '**')
            st.caption(citation['heading'].replace('\n', ' ') +
                       (f" · page {citation['page']}" if citation['page'] is not None else ' · transcript section'))
            st.code(citation['chunk_id'], language=None)
    left, right = st.columns(2)
    with left, st.container(border=True, key='next_card'):
        st.markdown('### A good next step')
        st.write(answer['next_concept'])
    with right, st.container(border=True, key='quiz_card'):
        st.markdown('### Check your understanding')
        st.write(answer['quiz_question'])
        st.caption('Open Quiz Room to try it and save your progress.')


def ask_mentors():
    left, right = st.columns([1.8, 1])
    with left:
        st.markdown('### What would you like to understand?')
        st.caption('Follow an idea from a clear explanation to a practical implementation.')
    with right:
        if st.button('Explore a verified example', width='stretch') and not preview_answer():
            st.info('No recorded example is available yet. Ask your first question below.')
    with st.container(border=True, key='question_card'):
        question = st.text_area('Your RAG question', placeholder='Why use RAG if the context window is already huge?',
                                height=100, max_chars=4000, key='ask_question')
        a, b, c = st.columns([1, 1.3, 1])
        with a:
            level = st.selectbox('Learning level', list(LEVELS), key='learning_level')
        with b:
            mentor = st.radio('Learn with', ['Both', 'Aishwarya', 'Arvind'], horizontal=True, key='mentor_choice')
        with c:
            st.write('')
            submitted = st.button('Ask the mentors →', type='primary', width='stretch', key='ask_submit')
        if level == 'Intermediate':
            st.caption('Intermediate pairs concepts with implementation detail using the existing builder explanation profile.')
    prompts = st.columns(3)
    for column, label, query in zip(prompts,
        ['Why RAG?', 'Hybrid vs reranking', 'Why chunk overlap?'],
        ['Why RAG if context window 1M?', 'Hybrid vs reranking?', 'Chunking overlap why?']):
        with column:
            st.button(label, on_click=set_question, args=(query,), width='stretch')
    if submitted:
        if not question.strip():
            st.warning('Add a question to begin.')
        else:
            animation = st.empty()
            animation.iframe(flow_html(question.strip()), height=560, alt="Eight-stage RAG learning animation with replay controls")
            pending_error = None
            with st.status('The mentors are reviewing the evidence…', expanded=True) as status:
                st.caption(' → '.join(STEPS))
                try:
                    with st.spinner('Finding sources, checking evidence, and preparing your explanation…'):
                        result = presentable_result(backend_service().ask(question.strip(), level, st.session_state['learner_id']))
                    animation.empty()
                    st.session_state['last_result'] = result
                    st.session_state['result_origin'] = ('Your latest question - grounded in the course corpus'
                        if result['status'] == 'answered' else 'Your latest question - answer withheld')
                    events = result['trace'].get('events', [])
                    st.caption('Completed: ' + ' → '.join(dict.fromkeys(e['node'].replace('_', ' ').title() for e in events)))
                    status.update(label='Evidence review complete' if result['status'] == 'answered' else 'Evidence review complete · answer withheld', state='complete', expanded=False)
                except Exception as error:
                    animation.empty()
                    st.session_state.pop('last_result', None)
                    st.session_state.pop('result_origin', None)
                    status.update(label='The mentors could not complete this request', state='error', expanded=False)
                    pending_error = error
            if pending_error is not None:
                report_ask_error(pending_error)
    result = presentable_result(st.session_state.get('last_result'))
    if result:
        st.iframe(flow_html(result['question'], result, local_chunks()), height=780, alt="Replay of the recorded question, retrieval scores, selected evidence and mentor answer")
        st.markdown('#### ' + result['question'])
        show_answer(result, mentor)
    else:
        st.markdown('<div class="welcome"><strong>Two perspectives. One grounded answer.</strong>Choose a question above, or explore a verified example.<br>Every answer brings its sources along.</div>', unsafe_allow_html=True)


def xray(chunks):
    st.markdown('### Follow the evidence')
    st.caption('RAG X-Ray ? See how your last question moved from intent to selected sources and a checked answer.')
    result = presentable_result(st.session_state.get('last_result'))
    if not result:
        st.info('Ask a question or explore a verified example to see its retrieval trace.')
        return
    st.iframe(flow_html(result['question'], result, chunks), height=780, alt="Replay of the recorded question, retrieval scores, selected evidence and mentor answer")
    trace = safe_trace(result['trace'])
    cols = st.columns(4)
    for col, label, value in zip(cols, ['Intent', 'Selected passages', 'Retries', 'Total time'],
        [str(trace.get('intent') or '—').replace('_', ' ').title(), len(trace.get('selected_chunk_ids', [])),
         trace.get('retries', 0), f"{trace.get('latency_ms', 0) / 1000:.1f}s"]):
        col.metric(label, value)
    with st.expander('Plan & search queries', expanded=True):
        st.json({'plan': trace.get('plan', {}), 'queries': trace.get('queries', [])})
    st.markdown('#### Tools used')
    st.dataframe(trace.get('tools_used', []), hide_index=True, width='stretch', alt='Tools actually used for the latest question')
    st.markdown('#### Candidate counts')
    st.dataframe(trace.get('candidate_counts', []), hide_index=True, width='stretch', alt='Candidate counts for each recorded retrieval attempt')
    scores = [dict(c, attempt=round_.get('attempt'), status=round_.get('rerank_status'))
              for round_ in trace.get('scores', []) for c in round_.get('candidates', [])]
    st.markdown('#### Candidate scores')
    st.dataframe(scores, hide_index=True, width='stretch', alt='Recorded vector, keyword, fusion and reranking scores by chunk')
    by_id = {c['chunk_id']: c for c in chunks}
    for key in trace.get('selected_chunk_ids', []):
        chunk = by_id.get(key)
        if chunk:
            with st.expander(chunk['source'] + ' · ' + key):
                st.caption(chunk['heading'])
                st.write(chunk['text'])
    with st.expander('Checks, retries & node timings'):
        st.json({key: trace.get(key, []) for key in ('retry_reason', 'self_checks', 'reflections', 'events')})
        st.json({'generation_validation': [{'attempt': run.get('attempt'),
            'status': run.get('status'), 'validation': run.get('validation')}
            for run in trace.get('generation_runs', [])]})


def concept_map():
    st.markdown('### Find your next connection')
    graph = read_json(ROOT / 'data/processed/concept_graph.json', {})
    nodes = {n['id']: n for n in graph.get('nodes', [])}
    if not nodes:
        st.info('The concept graph is not available yet.')
        return
    result = presentable_result(st.session_state.get('last_result'))
    if result and result['status'] == 'answered':
        st.success('Suggested next: ' + result['answer']['next_concept'])
    st.caption('A curated learning map across the Week 2 topics. Explore relationships and the next step in the learning path.')
    selected = st.selectbox('Explore a topic', list(nodes), format_func=lambda key: nodes[key]['label'])
    types = st.multiselect('Connections', ['depends_on', 'affects', 'compare_with', 'next_to_learn'],
                           default=['depends_on', 'affects', 'compare_with', 'next_to_learn'])
    edges = [e for e in graph['edges'] if e['type'] in types and selected in (e['source'], e['target'])]
    visible = {selected} | {e[key] for e in edges for key in ('source', 'target')}
    dot = ['digraph G { rankdir=LR; bgcolor="transparent"; graph [pad="0.3"];',
           'node [shape=box style="rounded,filled" fontname="Arial" fontsize=13 color="#d0e5db" fontcolor="#164c3d" margin="0.22,0.16"];',
           'edge [fontname="Arial" fontsize=10 color="#83af9c" fontcolor="#698477"];']
    for key in visible:
        dot.append(json.dumps(key) + ' [label=' + json.dumps(nodes[key]['label']) +
                   ' fillcolor="' + ('#d8eee3' if key == selected else '#ffffff') + '"];')
    for edge in edges:
        dot.append(json.dumps(edge['source']) + ' -> ' + json.dumps(edge['target']) +
                   ' [label=' + json.dumps(edge['type'].replace('_', ' ')) + '];')
    dot.append('}')
    st.graphviz_chart('\n'.join(dot), width='stretch', alt='Corpus concept relationships connected to the selected topic')
    following = [nodes[e['target']]['label'] for e in graph['edges'] if e['source'] == selected and e['type'] == 'next_to_learn']
    st.info('Next in the learning path: ' + (', '.join(following) if following else 'Review and connect the topics you have learned.'))
    st.dataframe([{'Topic': n['label'], 'Linked passages': len(n.get('chunk_ids', []))} for n in nodes.values()], hide_index=True, width='stretch', alt='Learning topics and their linked corpus passage counts')


def compare_lab():
    st.markdown('### Same question. Five ways to find evidence.')
    st.caption('Compare sources and ordering. Scores use different scales across methods.')
    with st.form('compare_form'):
        query = st.text_input('Comparison question', value='Hybrid search vs reranking?', max_chars=4000)
        run = st.form_submit_button('Compare approaches', type='primary')
    if run:
        if not query.strip():
            st.warning('Enter a comparison question.')
        else:
            with st.status('Comparing retrieval approaches…', expanded=True) as status:
                try:
                    result = backend_service().compare(query.strip(), st.session_state.get('learning_level', 'Beginner'),
                        st.session_state['learner_id'], progress=lambda name: st.write(name + ' · running'))
                    st.session_state['comparison'] = result
                    if result['agent_result']:
                        st.session_state['last_result'] = result['agent_result']
                        st.session_state['result_origin'] = 'Latest Agentic result from Compare Lab'
                    status.update(label='Comparison complete', state='complete', expanded=False)
                    # Earlier tabs have already rendered; refresh their last-answer/trace views.
                    st.rerun()
                except Exception:
                    status.update(label='Comparison unavailable', state='error', expanded=False)
                    st.error('The local backend could not complete the comparison. Please try again.')
    result = st.session_state.get('comparison')
    if result:
        st.caption(result['query'])
        st.dataframe(result['outcomes'], hide_index=True, width='stretch', alt='Completion status and latency for each retrieval method')
        st.dataframe(result['rows'], hide_index=True, width='stretch', height=560, alt='Top source passages and scores for each comparison method')
    else:
        st.info('Run a comparison to see the top five sources and score components for each approach.')


QUIZ_STOP = set('about after again also answer before being between both could each evidence example first from have into just like model more only other overlap question same should some source text than that their them then there these they this those through using very what when where which while with would chunk chunks'.split())


def quiz_terms(text):
    text = re.sub(r'\[[^\]]*\]', '', text)
    return [word.rstrip('s') for word in re.findall(r'[a-z]{4,}', text.lower()) if word not in QUIZ_STOP]


def grade_quiz(response, reference):
    terms = [word for word, _ in Counter(quiz_terms(reference)).most_common(12)]
    matches = sorted(set(quiz_terms(response)) & set(terms))
    correct = bool(terms) and len(matches) >= min(2, len(terms)) and len(matches) / len(terms) >= 0.20
    return {'correct': correct, 'matched': matches, 'review': [word for word in terms if word not in matches][:4]}


def quiz_room():
    st.markdown('### Explain it in your own words')
    result = presentable_result(st.session_state.get('last_result'))
    if not result or result['status'] != 'answered':
        st.info('Get an evidence-backed answer in Ask Mentors first. Your quiz will appear here.')
        return
    answer = result['answer']
    st.markdown('#### ' + answer['quiz_question'])
    st.caption('Practice check uses key terms from the mentor explanation. Review the evidence to judge your full reasoning.')
    quiz_id = result.get('conversation_id', result['question'])
    with st.form('quiz_form'):
        response = st.text_area('Your explanation', height=150, key='quiz_response_' + quiz_id, max_chars=4000)
        check = st.form_submit_button('Check & save my progress', type='primary')
    if check:
        if not response.strip():
            st.warning('Write an explanation before checking it.')
        else:
            feedback = grade_quiz(response, answer['aishwarya_concept'] + ' ' + answer['arvind_builder'])
            key = (quiz_id, answer['quiz_question'], response.strip())
            saved = st.session_state.setdefault('saved_quiz_attempts', set())
            try:
                if key not in saved:
                    from src.memory import Memory
                    graph = read_json(ROOT / 'data/processed/concept_graph.json', {})
                    topic = next((n['label'] for n in graph.get('nodes', []) if any(
                        re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', result['question'].lower())
                        for alias in n['aliases'])), 'RAG')
                    Memory(ROOT / 'data/app.db').record_quiz(st.session_state['learner_id'], topic,
                        answer['quiz_question'], response.strip(), bool(feedback['correct']))
                    saved.add(key)
                st.session_state['quiz_feedback'] = {'quiz_id': quiz_id, **feedback}
            except Exception:
                st.error('Your practice result could not be saved. Please try again.')
    feedback = st.session_state.get('quiz_feedback')
    if feedback and feedback['quiz_id'] == quiz_id:
        if feedback['correct']:
            st.success('Key ideas found. Your practice result is saved.')
        else:
            st.warning('Revisit the explanation and try connecting these ideas: ' + ', '.join(feedback['review']))
            st.caption('Your practice attempt was saved so this topic can be revisited.')
        st.caption('Ideas matched: ' + (', '.join(feedback['matched']) or 'None yet'))
        with st.expander('Review the mentor explanation'):
            st.write(answer['aishwarya_concept'])


METRICS = {'Precision@5': ['precision_at_5', 'precision@5', 'precision_5'],
           'Recall@5': ['recall_at_5', 'recall@5', 'recall_5'], 'nDCG@5': ['ndcg_at_5', 'ndcg@5', 'ndcg'],
           'Groundedness': ['groundedness'], 'Citation accuracy': ['citation_accuracy'],
           'Refusal accuracy': ['refusal_accuracy'], 'Latency (ms)': ['latency_ms', 'average_latency_ms']}


def evaluation_metrics():
    paths = [ROOT / 'data/processed' / name for name in ('evaluation_results.json', 'evaluation_report.json', 'evaluation.json')]
    paths.append(ROOT / 'data/golden/evaluation_results.json')
    for path in paths:
        data = read_json(path)
        if isinstance(data, dict):
            data = data.get('metrics', data)
            if isinstance(data, dict):
                values = {label: next((data[key] for key in aliases if type(data.get(key)) in (int, float) and math.isfinite(data[key])), None)
                          for label, aliases in METRICS.items()}
                return values, path.name
    return {label: None for label in METRICS}, None


def evaluation():
    st.markdown('### Measure what the evidence supports')
    values, filename = evaluation_metrics()
    if filename:
        st.caption('Loaded results: ' + filename)
    else:
        st.info('No evaluation results yet. Metrics will appear here after an evaluation run is saved.')
    for start in range(0, len(values), 4):
        columns = st.columns(4)
        for column, (label, value) in zip(columns, list(values.items())[start:start + 4]):
            column.metric(label, '—' if value is None else f'{value:.3f}')
    st.caption('Unmeasured metrics remain blank. Recorded smoke checks are not a golden-set evaluation.')


def source_library(chunks, inventory):
    st.markdown('### The knowledge behind every answer')
    counts = Counter(c['source'] for c in chunks)
    columns = st.columns(4)
    for col, label, value in zip(columns, ['PDF handouts', 'Transcripts', 'OCR completed', 'Retrievable chunks'],
        [sum(r['Type'] == 'PDF' for r in inventory), sum('Transcript' in r['Type'] for r in inventory),
         sum(r['OCR'] == 'Done' for r in inventory), len(chunks)]):
        col.metric(label, value)
    st.caption('Inventory from the corpus manifest. OCR completed for the four image-only PDFs; the other PDFs have a text layer.')
    query = st.text_input('Find a source or topic', key='source_search')
    rows = [{**row, 'Chunks': counts[row['Source']]} for row in inventory
            if query.lower() in (row['Source'] + ' ' + row['Topic']).lower()]
    st.dataframe(rows, hide_index=True, width='stretch', alt='Curated source inventory with topic, OCR status and chunk counts')
    if chunks:
        source = st.selectbox('Browse passages from a source', sorted(counts))
        passages = [c for c in chunks if c['source'] == source]
        selected = st.selectbox('Passage', range(len(passages)),
                                format_func=lambda i: passages[i]['heading'].replace('\n', ' ')[:120])
        with st.expander('Read selected passage'):
            st.caption(passages[selected]['chunk_id'])
            st.write(passages[selected]['text'])


def main():
    st.set_page_config(page_title='Mini Arvind & Aishwarya on RAG', page_icon='✦', layout='wide', initial_sidebar_state='collapsed')
    st.markdown(CSS + EXPERIENCE_CSS, unsafe_allow_html=True)
    st.session_state.setdefault('learner_id', 'ui_' + str(uuid.uuid4()))
    if st.query_params.get('replay') == 'latest' and not st.session_state.get('last_result'):
        load_latest_run()
    if st.query_params.get('example') == 'hybrid' and not st.session_state.get('last_result'):
        preview_answer()
    chunks, inventory = local_chunks(), manifest_rows()
    with st.sidebar:
        st.markdown('<div class="brand">Mini Mentors<span>✦</span></div>', unsafe_allow_html=True)
        st.caption('LEARNING LAB / WEEK 02')
        st.markdown('### Your RAG workspace')
        st.write('Learn the idea. Inspect the evidence. Try it yourself.')
        st.metric('Passages ready to explore', len(chunks))
        st.caption('Your quiz progress is saved to this local workspace.')
    st.markdown(hero_html(ROOT), unsafe_allow_html=True)
    tabs = st.tabs(TABS)
    with tabs[0]: ask_mentors()
    with tabs[1]: xray(chunks)
    with tabs[2]: concept_map()
    with tabs[3]: compare_lab()
    with tabs[4]: quiz_room()
    with tabs[5]: evaluation()
    with tabs[6]: source_library(chunks, inventory)
    st.markdown('<div class="footer">Built to make learning visible. Answers grounded in the Week 2 corpus.</div>', unsafe_allow_html=True)


if __name__ == '__main__':
    main()
