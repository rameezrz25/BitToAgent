"""Optional, bounded LangGraph demonstration for a synthetic UART clock case."""

import json
from collections.abc import Callable
from typing import Any, TypedDict

from bittoagent.agent import decide
from bittoagent.approval import SimulationApproval
from bittoagent.model import ModelClient
from bittoagent.tools import ToolRegistry


class Evidence(TypedDict):
    source_id: str
    text: str


class WorkflowState(TypedDict):
    messages: list[dict[str, str]]
    evidence: list[Evidence]
    tool_results: list[dict[str, Any]]
    status: str
    next_action: str
    decision: dict[str, Any]
    steps: int
    tool_calls: int
    report: str
    citations: list[str]
    approval_request: dict[str, Any]


class TransientRetrievalError(Exception):
    """The injected retrieval operation may safely be attempted again."""


def retry_retrieval(retrieve: Callable[[str], list[Evidence]], question: str, attempts: int) -> list[Evidence]:
    if attempts < 1 or attempts > 5:
        raise ValueError('attempts must be between 1 and 5')
    for attempt in range(attempts):
        try:
            return retrieve(question)
        except TransientRetrievalError:
            if attempt + 1 == attempts:
                raise
    raise AssertionError('unreachable')


CLOCK_SOURCE = 'SIM-UART-CLOCK-OBS'
DOC_SOURCE = 'SIM-UART-CLOCK-DOC'
CLOCK_OBSERVATION = 'Synthetic observation: UART_CLOCK enabled = false.'
CLOCK_DOCUMENTATION = 'Synthetic fixture: UART requires UART_CLOCK enabled to operate.'


def retrieve_clock_fixture(_question: str) -> list[Evidence]:
    """Supply fixed, synthetic evidence. This is not hardware telemetry."""
    return [{'source_id': CLOCK_SOURCE, 'text': CLOCK_OBSERVATION},
            {'source_id': DOC_SOURCE, 'text': CLOCK_DOCUMENTATION}]


def verify_clock_diagnosis(evidence: list[Evidence], citations: list[str]) -> bool:
    """Require both exact fixture facts and matching citations; no general entailment."""
    facts = {(item['source_id'], item['text']) for item in evidence}
    return (set(citations) == {CLOCK_SOURCE, DOC_SOURCE}
            and (CLOCK_SOURCE, CLOCK_OBSERVATION) in facts
            and (DOC_SOURCE, CLOCK_DOCUMENTATION) in facts)


def build_firmware_graph(model: ModelClient, registry: ToolRegistry,
                         retrieve: Callable[[str], list[Evidence]], *, max_steps: int = 6,
                         max_tool_calls: int = 3, retry_attempts: int = 2,
                         approval: SimulationApproval | None = None):
    """Build a graph with explicit route, budgets and an uncertainty-first report."""
    if max_steps < 1 or max_steps > 50 or max_tool_calls < 0 or max_tool_calls > 50 or not 1 <= retry_attempts <= 5:
        raise ValueError('Invalid workflow limits')
    from langgraph.graph import END, START, StateGraph

    def planner(state: WorkflowState) -> dict[str, Any]:
        if state['steps'] >= max_steps:
            return {'status': 'step_limit', 'next_action': 'stop'}
        try:
            decision = decide(model, state['messages'], registry)
        except Exception:
            return {'status': 'invalid_plan', 'next_action': 'stop'}
        if decision.action == 'tool' and state['tool_calls'] >= max_tool_calls:
            return {'status': 'tool_limit', 'next_action': 'stop', 'steps': state['steps'] + 1}
        return {'decision': decision.model_dump(), 'next_action': decision.action,
                'steps': state['steps'] + 1}

    def retrieval(state: WorkflowState) -> dict[str, Any]:
        try:
            evidence = retry_retrieval(retrieve, state['messages'][0]['content'], retry_attempts)
            # Keep state JSON-serializable and reject malformed records.
            if not isinstance(evidence, list) or not all(isinstance(e, dict) and set(e) == {'source_id', 'text'} and all(isinstance(v, str) for v in e.values()) for e in evidence):
                raise ValueError('Invalid evidence')
            messages = state['messages'] + [{'role': 'user', 'content': json.dumps({'evidence': evidence})}]
            return {'evidence': evidence, 'messages': messages}
        except Exception:
            return {'status': 'retrieval_failed'}

    def tool(state: WorkflowState) -> dict[str, Any]:
        try:
            choice = state['decision']
            result = registry.invoke(choice['name'], choice['arguments'])
            records = state['tool_results'] + [{'name': choice['name'], 'result': result}]
            messages = state['messages'] + [{'role': 'user', 'content': json.dumps({'tool_result': result})}]
            return {'tool_results': records, 'tool_calls': state['tool_calls'] + 1, 'messages': messages}
        except Exception:
            return {'status': 'tool_failed', 'tool_calls': state['tool_calls'] + 1}

    def approval_node(state: WorkflowState) -> dict[str, Any]:
        if approval is None:
            return {'status': 'approval_unavailable'}
        try:
            request = approval.request(state['decision']['arguments'])
        except ValueError:
            return {'status': 'invalid_simulation'}
        return {'status': 'approval_required', 'approval_request': request,
                'report': 'Simulation paused for human approval; no write has occurred.'}

    def report(state: WorkflowState) -> dict[str, Any]:
        citations = state['decision']['citations']
        if verify_clock_diagnosis(state['evidence'], citations):
            return {'status': 'complete', 'citations': citations,
                    'report': ('Synthetic UART clock is disabled. Evidence: the fixture observation and clock requirement. '
                               'Proposed fix: enable UART_CLOCK after review; no hardware write was performed.')}
        return {'status': 'uncertain', 'citations': [],
                'report': 'Insufficient verified fixture evidence to diagnose the UART clock.'}

    def after_action(state: WorkflowState) -> str:
        return 'planner' if state['status'] == 'running' else END

    graph = StateGraph(WorkflowState)
    for name, node in [('planner', planner), ('retrieval', retrieval), ('tool', tool), ('approval', approval_node), ('report', report)]:
        graph.add_node(name, node)
    graph.add_edge(START, 'planner')
    graph.add_conditional_edges('planner', lambda state: state['next_action'],
                                {'retrieve': 'retrieval', 'tool': 'tool', 'final': 'report', 'simulate_write': 'approval', 'stop': END})
    graph.add_conditional_edges('retrieval', after_action, {'planner': 'planner', END: END})
    graph.add_conditional_edges('tool', after_action, {'planner': 'planner', END: END})
    graph.add_edge('approval', END)
    graph.add_edge('report', END)
    return graph.compile()


def run_firmware_workflow(model: ModelClient, question: str, registry: ToolRegistry,
                          retrieve: Callable[[str], list[Evidence]] = retrieve_clock_fixture, **limits: Any) -> WorkflowState:
    if not question.strip():
        raise ValueError('question must not be empty')
    graph = build_firmware_graph(model, registry, retrieve, **limits)
    initial: WorkflowState = {'messages': [{'role': 'user', 'content': question}], 'evidence': [],
                              'tool_results': [], 'status': 'running', 'next_action': '',
                              'decision': {}, 'steps': 0, 'tool_calls': 0, 'report': '', 'citations': [], 'approval_request': {}}
    # LangGraph's own recursion guard must exceed the explicitly enforced step budget.
    return graph.invoke(initial, config={'recursion_limit': 2 * limits.get('max_steps', 6) + 4})


def resume_simulation(approval: SimulationApproval, request: dict[str, Any], *, approved: bool) -> dict[str, Any]:
    """A human approves or denies the exact pending request; only a simulation runs."""
    if set(request) != {'request_id', 'tool', 'arguments'} or request['tool'] != 'simulate_uart_clock_write':
        raise ValueError('Invalid approval request')
    approval.decide(request['request_id'], approved)
    if not approved:
        return {'status': 'denied', 'simulated': False}
    return {'status': 'simulated', **approval.execute(request['request_id'], request['arguments'])}
