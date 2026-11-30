import json

import pytest

from bittoagent.agent import run_agent
from bittoagent.approval import SimulationApproval
from bittoagent.firmware_workflow import (
    CLOCK_SOURCE, DOC_SOURCE, TransientRetrievalError, retry_retrieval,
    retrieve_clock_fixture, run_firmware_workflow,
)
from bittoagent.tools import default_registry


class SequenceModel:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.calls = []

    def chat(self, messages):
        self.calls.append(messages)
        return json.dumps(next(self.replies))


def decision(action, **kwargs):
    return {'action': action, **kwargs}


def test_plain_agent_plans_observes_and_finishes():
    model = SequenceModel([decision('tool', name='decode_register', arguments={'value': 3}),
                           decision('final', answer='RX ready and overrun')])
    result = run_agent(model, 'Decode UART status 3', default_registry())
    assert result['stop_reason'] == 'final'
    assert result['tool_results'][0]['result']['overrun']
    assert 'tool_result' in model.calls[1][-1]['content']


def test_plain_agent_limits_looping_model():
    model = SequenceModel([decision('tool', name='decode_register', arguments={'value': 0})] * 8)
    result = run_agent(model, 'repeat', default_registry(), max_tool_calls=2, max_steps=6)
    assert result['stop_reason'] == 'tool_limit'
    assert len(result['tool_results']) == 2
    model = SequenceModel([decision('tool', name='decode_register', arguments={'value': 0})] * 3)
    assert run_agent(model, 'repeat', default_registry(), max_steps=2)['stop_reason'] == 'step_limit'


def test_approval_binds_arguments_is_single_use_and_denial_stops():
    gate = SimulationApproval()
    args = {'register': 'UART_CLOCK', 'value': 1}
    pending = gate.request(args)
    gate.decide(pending['request_id'], False)
    with pytest.raises(PermissionError):
        gate.execute(pending['request_id'], args)
    pending = gate.request(args)
    gate.decide(pending['request_id'], True)
    with pytest.raises(PermissionError):
        gate.execute(pending['request_id'], {'register': 'UART_CLOCK', 'value': 0})
    with pytest.raises(PermissionError):
        gate.execute(pending['request_id'], args)
    pending = gate.request(args)
    gate.decide(pending['request_id'], True)
    assert gate.execute(pending['request_id'], args)['simulated'] is True
    with pytest.raises(PermissionError):
        gate.execute(pending['request_id'], args)


def test_retry_is_bounded_and_only_transient():
    calls = []
    def transient(_):
        calls.append(1)
        if len(calls) < 3:
            raise TransientRetrievalError()
        return []
    assert retry_retrieval(transient, 'q', 3) == []
    assert len(calls) == 3
    calls.clear()
    with pytest.raises(TransientRetrievalError):
        retry_retrieval(transient, 'q', 2)
    assert len(calls) == 2
    calls.clear()
    def permanent(_):
        calls.append(1)
        raise ValueError('permanent')
    with pytest.raises(ValueError):
        retry_retrieval(permanent, 'q', 3)
    assert len(calls) == 1


def test_graph_fixture_retrieval_tool_and_report():
    pytest.importorskip('langgraph')
    model = SequenceModel([decision('retrieve'), decision('tool', name='decode_register', arguments={'value': 0}),
                           decision('final', citations=[CLOCK_SOURCE, DOC_SOURCE])])
    result = run_firmware_workflow(model, 'Why is the UART silent?', default_registry())
    assert result['status'] == 'complete'
    assert 'clock is disabled' in result['report']
    assert 'enable UART_CLOCK' in result['report']
    assert result['tool_results'][0]['result']['value'] == 0
    assert result['citations'] == [CLOCK_SOURCE, DOC_SOURCE]
    assert json.loads(json.dumps(result))['status'] == 'complete'


def test_graph_returns_uncertainty_for_fabricated_or_missing_evidence():
    pytest.importorskip('langgraph')
    model = SequenceModel([decision('final', answer='invented', citations=[CLOCK_SOURCE, DOC_SOURCE])])
    result = run_firmware_workflow(model, 'why?', default_registry())
    assert result['status'] == 'uncertain' and 'invented' not in result['report']
    model = SequenceModel([decision('retrieve'), decision('final', citations=['FAKE'])])
    result = run_firmware_workflow(model, 'why?', default_registry())
    assert result['status'] == 'uncertain'


def test_graph_budgets_and_failure_routes():
    pytest.importorskip('langgraph')
    model = SequenceModel([decision('retrieve')] * 5)
    assert run_firmware_workflow(model, 'why?', default_registry(), max_steps=2)['status'] == 'step_limit'
    model = SequenceModel([decision('tool', name='decode_register', arguments={'value': 0})] * 5)
    assert run_firmware_workflow(model, 'why?', default_registry(), max_tool_calls=1)['status'] == 'tool_limit'
    model = SequenceModel([decision('tool', name='not_allowed')])
    assert run_firmware_workflow(model, 'why?', default_registry())['status'] == 'tool_failed'
    model = SequenceModel([decision('retrieve')])
    def fail(_):
        raise ValueError('bad')
    assert run_firmware_workflow(model, 'why?', default_registry(), retrieve=fail)['status'] == 'retrieval_failed'


def test_graph_pauses_for_explicit_simulation_approval():
    pytest.importorskip('langgraph')
    from bittoagent.firmware_workflow import resume_simulation
    gate = SimulationApproval()
    args = {'register': 'UART_CLOCK', 'value': 1}
    model = SequenceModel([decision('simulate_write', arguments=args)])
    state = run_firmware_workflow(model, 'simulate a fix', default_registry(), approval=gate)
    assert state['status'] == 'approval_required'
    request = state['approval_request']
    assert resume_simulation(gate, request, approved=False) == {'status': 'denied', 'simulated': False}
    model = SequenceModel([decision('simulate_write', arguments=args)])
    state = run_firmware_workflow(model, 'simulate a fix', default_registry(), approval=gate)
    altered = json.loads(json.dumps(state['approval_request']))
    altered['arguments']['value'] = 0
    with pytest.raises(PermissionError):
        resume_simulation(gate, altered, approved=True)
    model = SequenceModel([decision('simulate_write', arguments=args)])
    state = run_firmware_workflow(model, 'simulate a fix', default_registry(), approval=gate)
    assert resume_simulation(gate, state['approval_request'], approved=True)['simulated'] is True
    model = SequenceModel([decision('simulate_write', arguments=args)])
    assert run_firmware_workflow(model, 'simulate a fix', default_registry())['status'] == 'approval_unavailable'
