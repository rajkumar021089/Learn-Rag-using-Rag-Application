"""Bounded LangGraph orchestration, or the equivalent sequential state machine.

python -m src.agent_loop --smoke
python -m src.agent_loop "Why use RAG with a long context window?"
"""

import argparse
import json
import os
from pathlib import Path
import time

from src.agent_planner import plan
from src.agent_router import route
from src.query_rewrite import QueryRewriter
from src.bm25_index import validate_filters
from src.generation import ChatClient, Generator, refusal, context, generation_failure, verification_failure, GenerationValidationError
from src.graphrag import ConceptGraph
from src.memory import Memory
from src.retrieval import ROOT, from_env as retrieval_from_env
from src.self_check import SelfChecker
from src.tools import Toolset, merge_candidates
from src.runtime import backend_revision
from src.trace import event, new_trace, usage

SMOKE_QUESTIONS = ['Why RAG if context window 1M?', 'Hybrid vs reranking?',
                   'Chunking overlap why?', 'What is the current weather in Kuwait?']
BACKEND_REVISION = backend_revision()
NODES = ('route', 'plan', 'retrieve', 'rerank', 'self_check', 'generate', 'reflect')


class Agent:
    def __init__(self, tools, generator, checker, memory, max_retries=2, engine='auto', rewriter=None):
        if type(max_retries) is not int or not 0 <= max_retries <= 2:
            raise ValueError('Agent retries must be between zero and two')
        if engine not in ('auto', 'langgraph', 'state-machine'):
            raise ValueError('Unknown orchestration engine')
        self.tools, self.generator, self.checker, self.memory = tools, generator, checker, memory
        self.rewriter = rewriter or QueryRewriter()
        self.max_retries, self.engine, self.workflow = max_retries, 'state-machine', None
        if engine != 'state-machine':
            try:
                from langgraph.graph import StateGraph, START, END
            except ImportError:
                if engine == 'langgraph':
                    raise ValueError('LangGraph is not installed') from None
            else:
                graph = StateGraph(dict)
                for name in NODES:
                    graph.add_node(name, self._node(name))
                graph.add_edge(START, 'route')
                for a, b in zip(NODES[:4], NODES[1:5]):
                    graph.add_edge(a, b)
                graph.add_conditional_edges('self_check', lambda s: s['next'],
                                            {'retrieve': 'retrieve', 'generate': 'generate'})
                graph.add_edge('generate', 'reflect')
                graph.add_conditional_edges('reflect', lambda s: s['next'], {'retrieve': 'retrieve', 'end': END})
                self.workflow = graph.compile()
                self.engine = 'langgraph'

    def _node(self, name):
        def invoke(state):
            started = time.perf_counter()
            attempt = state['attempt']
            result = getattr(self, '_' + name)(state)
            event(result['trace'], name, started, attempt=attempt)
            return result
        return invoke

    def _route(self, state):
        state['routing'] = route(state['question'], self.tools.graph)
        state['trace']['intent'] = state['routing']['intent']
        return state

    def _plan(self, state):
        rewrite = self.rewriter.rewrite(state['question'], state['routing'], self.tools.graph)
        state['trace']['query_rewrite'] = rewrite
        usage(state['trace'], 'query_rewrite', rewrite['usage'])
        state['plan'] = plan(state['question'], state['routing'], self.tools.graph, rewrite)
        state['plan']['max_retries'] = self.max_retries
        state['trace']['plan'] = state['plan']
        return state

    def _retrieve(self, state):
        query = state['plan']['queries'][state['attempt']]
        state.update(active_query=query, should_refuse=False, generation_error=None, answer=None,
                     effective_question=state['question'])
        if query not in state['trace']['queries']:
            state['trace']['queries'].append(query)
        groups, counts, tool_context = [], {}, {}
        for name in state['plan']['tools']:
            started = time.perf_counter()
            tool_query = query
            try:
                result = self.tools.execute(name, tool_query, learner_id=state['learner_id'],
                                            filters=state['filters'], defer_rerank=True)
                groups.append(result['candidates'])
                counts[name] = len(result['candidates'])
                tool_context[name] = result['context']
                if name == 'memory' and state['routing']['intent'] == 'quiz':
                    weak = result['context'].get('weak_topics', [])
                    if weak:
                        focus = weak[0]['topic']
                        query = (query + ' ' + focus)[:4000]
                        state['active_query'] = query
                        state['effective_question'] = state['question'] + ' Focus this quiz on the recorded weak topic: ' + focus
                        state['trace']['learning_focus'] = focus
                        if query not in state['trace']['queries']:
                            state['trace']['queries'].append(query)
                trace = result['trace']
                state['trace'].setdefault('retrieval_runs', []).append({
                    'tool': name, 'query': tool_query, 'attempt': state['attempt'],
                    'telemetry': trace, 'candidates': result['candidates']})
                details = {k: trace[k] for k in ('vector_candidates', 'bm25_candidates', 'query_tokens_embedded') if k in trace}
                state['trace']['tools_used'].append({'name': name, 'query': tool_query, 'attempt': state['attempt'],
                    'status': 'success', 'candidate_count': counts[name], **details,
                    'latency_ms': round((time.perf_counter() - started) * 1000, 2)})
            except Exception as error:
                counts[name] = 0
                state['trace']['tools_used'].append({'name': name, 'query': tool_query, 'attempt': state['attempt'],
                    'status': 'failed', 'error_type': type(error).__name__, 'candidate_count': 0,
                    'latency_ms': round((time.perf_counter() - started) * 1000, 2)})
        state['candidates'] = merge_candidates(groups, limit=20)
        state['tool_context'] = tool_context
        state['trace']['candidate_counts'].append({'attempt': state['attempt'], **counts,
                                                  'merged': len(state['candidates'])})
        return state

    def _rerank(self, state):
        ranker = self.tools.retriever.reranker
        ranked = ranker.rerank(state['effective_question'], state['candidates'], top_k=5)
        state['selected'] = ranked
        state['trace']['scores'].append({'attempt': state['attempt'], 'rerank_status': ranker.last_trace['status'],
            'rerank_details': dict(ranker.last_trace),
            'input_candidates': [dict(c) for c in state['candidates']],
            'candidates': [dict(c) for c in ranked]})
        usage(state['trace'], 'rerank', ranker.last_trace.get('usage'))
        return state

    def _retry(self, state, reason):
        if state['attempt'] < self.max_retries and state['routing']['intent'] != 'out_of_scope':
            state['trace']['retry_reason'].append({'attempt': state['attempt'], 'reason': reason})
            state['attempt'] += 1
            state['trace']['retries'] = state['attempt']
            state['next'] = 'retrieve'
            return True
        return False

    def _self_check(self, state):
        verdict = self.checker.evidence(state['effective_question'], state['selected'])
        usage(state['trace'], 'evidence_check', self.checker.client.last_usage)
        state['trace'].setdefault('self_checks', []).append({'attempt': state['attempt'], **verdict})
        state['trace']['evidence_status'] = ('supported' if verdict['supported'] else
            'unverified' if verdict['reason'].startswith('coverage_check_failed:') else 'insufficient_evidence')
        if verdict['supported']:
            state['selected'] = [c for c in state['selected'] if c['chunk_id'] in verdict['chunk_ids']]
            state['trace']['selected_chunk_ids'] = [c['chunk_id'] for c in state['selected']]
            state['next'] = 'generate'
        elif not self._retry(state, verdict['reason']):
            state['selected'] = []
            state['trace']['selected_chunk_ids'] = []
            state.update(should_refuse=True, refusal_reason=verdict['reason'], next='generate')
            if verdict['reason'].startswith('coverage_check_failed:'):
                state['trace']['failure_stage'] = 'coverage'
            elif (verdict['reason'] == 'no_verified_relevant_evidence' and state['candidates']
                  and self.tools.retriever.reranker.last_trace.get('status') != 'success'):
                state['trace']['failure_stage'] = 'rerank'
        return state

    def _generate(self, state):
        if state['should_refuse']:
            state['answer'] = refusal()
            return state
        try:
            state['trace'].setdefault('generation_runs', []).append({
                'attempt': state['attempt'], 'question': state['effective_question'],
                'context': context(state['selected'])})
            state['answer'] = self.generator.generate(state['effective_question'], state['selected'], level=state['level'])
            state['trace']['generation_runs'][-1]['status'] = 'success'
            diagnostic = getattr(self.generator, 'last_trace', {})
            if isinstance(diagnostic, dict):
                state['trace']['generation_runs'][-1]['validation'] = dict(diagnostic)
            usage(state['trace'], 'generation', self.generator.client.last_usage)
        except Exception as error:
            usage(state['trace'], 'generation_failed', self.generator.client.last_usage)
            state['generation_error'] = 'generation_failed:' + type(error).__name__
            state['trace']['generation_runs'][-1].update(status='failed', error_type=type(error).__name__)
            if isinstance(error, GenerationValidationError):
                state['trace']['generation_runs'][-1]['validation_code'] = error.code
                state['trace']['generation_runs'][-1]['validation'] = dict(self.generator.last_trace)
        return state

    def _reflect(self, state):
        if state['should_refuse']:
            verdict = {'supported': False, 'reason': state['refusal_reason']}
        elif state['generation_error']:
            verdict = {'supported': False, 'reason': state['generation_error']}
        else:
            verdict = self.checker.answer(state['effective_question'], state['answer'], state['selected'], level=state['level'])
            usage(state['trace'], 'grounding_audit', self.checker.client.last_usage)
        state['trace'].setdefault('reflections', []).append({'attempt': state['attempt'], **verdict})
        if verdict['reason'] == 'unsupported_answer_claims' and hasattr(self.generator, 'grounding_feedback'):
            self.generator.grounding_feedback(state['question'], verdict.get('unsupported_fields', []))
        if not verdict['supported'] and not state['should_refuse'] and self._retry(state, verdict['reason']):
            return state
        if not verdict['supported']:
            state['status'] = 'refused'
            state['answer'] = (generation_failure() if state['generation_error'] else
                verification_failure() if state['trace'].get('failure_stage') in ('coverage', 'rerank') else refusal())
            if state['generation_error']:
                state['trace']['failure_stage'] = 'generation'
            state['trace']['selected_chunk_ids'] = []
        else:
            state['status'] = 'answered'
        state['next'] = 'end'
        return state

    def run(self, question, learner_id='local', level='beginner', filters=None):
        if not isinstance(question, str) or not question.strip() or len(question) > 4000:
            raise ValueError('Question must contain 1-4000 characters')
        if level not in ('beginner', 'builder') or not isinstance(learner_id, str) or not learner_id.strip():
            raise ValueError('Invalid learner or level')
        validate_filters(filters)
        started = time.perf_counter()
        state = {'question': question, 'learner_id': learner_id, 'level': level,
                 'filters': filters, 'attempt': 0, 'trace': new_trace(question)}
        if self.workflow is not None:
            state = self.workflow.invoke(state, config={'recursion_limit': 64})
        else:
            name = 'route'
            while name != 'end':
                state = self._node(name)(state)
                name = state['next'] if name in ('self_check', 'reflect') else NODES[NODES.index(name) + 1]
        state['trace']['latency_ms'] = round((time.perf_counter() - started) * 1000, 2)
        state['trace']['engine'] = self.engine
        if state['status'] == 'error':
            state['trace']['failure_stage'] = 'generation'
        conversation_id = self.memory.save(learner_id, question, state['answer'], state['trace'], state['status'])
        return {'question': question, 'status': state['status'],
                'evidence_status': state['trace'].get('evidence_status', 'insufficient_evidence'),
                'answer': state['answer'],
                'trace': state['trace'], 'conversation_id': conversation_id}


def from_env(root=ROOT, engine='auto'):
    root = Path(root)
    retriever = retrieval_from_env(root)
    memory = Memory(root / 'data/app.db')
    graph = ConceptGraph.load(root / 'data/processed/concept_graph.json', retriever.bm25)
    client = ChatClient.from_env()
    return Agent(Toolset(retriever, graph, memory), Generator(client),
                 SelfChecker(client, retriever.min_relevance), memory,
                 max_retries=int(os.environ.get('MAX_AGENT_RETRIES', '2')), engine=engine,
                 rewriter=QueryRewriter.from_env())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question', nargs='?')
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--engine', choices=['auto', 'langgraph', 'state-machine'], default='auto')
    parser.add_argument('--level', choices=['beginner', 'builder'], default='beginner')
    parser.add_argument('--learner-id', default='local')
    args = parser.parse_args()
    if not args.question and not args.smoke:
        parser.error('Supply a question or --smoke')
    agent = from_env(engine=args.engine)
    results = []
    output = ROOT / 'data/processed/agent_report.json'
    for question in SMOKE_QUESTIONS if args.smoke else [args.question]:
        result = agent.run(question, learner_id=args.learner_id, level=args.level)
        results.append(result)
        output.write_text(json.dumps(results, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
        summary_trace = {key: result['trace'][key] for key in
                         ('intent', 'plan', 'tools_used', 'queries', 'candidate_counts', 'selected_chunk_ids',
                          'scores', 'retry_reason', 'retries', 'latency_ms', 'engine')}
        print(json.dumps({'question': question, 'status': result['status'], 'answer': result['answer'],
                          'trace': summary_trace}, ensure_ascii=True, indent=2), flush=True)
    print('Complete answers and traces: data/processed/agent_report.json; memory: data/app.db')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Agent stopped ({type(error).__name__}); check local inputs/configuration and provider availability.')
        raise SystemExit(1) from None
