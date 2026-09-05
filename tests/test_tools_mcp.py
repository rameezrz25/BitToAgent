import asyncio
import sys

import pytest
from pydantic import ValidationError

from bittoagent.model import FakeModel
from bittoagent.tools import (
    DecodeInput, DecodeResult, Tool, default_registry, read_workspace_file,
    run_model_tool_call,
)


def test_registry_validates_and_decodes():
    registry = default_registry()
    assert registry.invoke('decode_register', {'value': 3}) == {
        'value': 3, 'rx_ready': True, 'overrun': True, 'reserved_bits': 0}
    with pytest.raises(ValidationError):
        registry.invoke('decode_register', {'value': '3'})
    with pytest.raises(ValidationError):
        registry.invoke('decode_register', {'value': 256})
    with pytest.raises(ValueError):
        registry.invoke('unknown', {})
    with pytest.raises(ValueError):
        registry.register(Tool('decode_register', DecodeInput, DecodeResult, lambda x: x))


def test_log_parser_rejects_malformed():
    registry = default_registry()
    result = registry.invoke('parse_uart_log', {'text': '[ERROR] UART: overrun\n[INFO] UART: ready'})
    assert [event['level'] for event in result['events']] == ['ERROR', 'INFO']
    with pytest.raises(ValueError):
        registry.invoke('parse_uart_log', {'text': 'bad line'})


def test_file_allowlist_and_symlink(tmp_path):
    (tmp_path / 'allowed.txt').write_text('fixture')
    assert read_workspace_file(tmp_path, {'allowed.txt'}, 'allowed.txt') == 'fixture'
    with pytest.raises(ValueError):
        read_workspace_file(tmp_path, {'allowed.txt'}, '../secret')
    (tmp_path / 'link').symlink_to(tmp_path / 'allowed.txt')
    with pytest.raises(ValueError):
        read_workspace_file(tmp_path, {'link'}, 'link')
    with pytest.raises(ValueError):
        read_workspace_file(tmp_path, {'allowed.txt'}, 'allowed.txt', max_bytes=2)


def test_fake_model_single_validated_call():
    model = FakeModel('{"name":"decode_register","arguments":{"value":3}}')
    assert run_model_tool_call(model, 'decode 3', default_registry())['overrun'] is True
    with pytest.raises((ValidationError, ValueError)):
        run_model_tool_call(FakeModel('{"name":"unknown","arguments":{}}'), 'x', default_registry())


def test_real_mcp_stdio():
    pytest.importorskip('mcp')
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from bittoagent.mcp_client import MCPTrustError, TrustedMCPClient, TrustedServer, schema_digest

    async def run():
        args = ('-m', 'bittoagent.mcp_server')
        params = StdioServerParameters(command=sys.executable, args=list(args))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                assert {tool.name for tool in tools} == {'decode_register_tool', 'parse_uart_log_tool'}
                schemas = {tool.name: schema_digest({'input': tool.inputSchema, 'output': tool.outputSchema}) for tool in tools}
                resource = await session.read_resource('bittoagent://fixtures/uart-status')
                assert 'RX_READY' in resource.contents[0].text
                with pytest.raises(Exception):
                    await session.read_resource('file:///etc/passwd')
                prompt = await session.get_prompt('uart_diagnostic', {'symptom': 'overrun'})
                assert 'overrun' in prompt.messages[0].content.text
        config = TrustedServer(sys.executable, args, schemas)
        client = TrustedMCPClient({'local': config}, 'local')
        result = await client.call('decode_register_tool', {'value': 3})
        assert result['rx_ready'] and result['overrun']
        with pytest.raises(ValueError):
            await client.call('decode_register_tool', {'value': 999})
        with pytest.raises(MCPTrustError):
            await client.call('not_approved', {})
        disconnected = TrustedServer(sys.executable, ('-c', 'pass'), schemas)
        with pytest.raises(Exception):
            await TrustedMCPClient({'local': disconnected}, 'local').call('decode_register_tool', {'value': 3})
        with pytest.raises(MCPTrustError):
            await TrustedMCPClient({'local': TrustedServer(sys.executable, args, {'decode_register_tool': 'wrong'})}, 'local').call('decode_register_tool', {'value': 3})
        with pytest.raises(MCPTrustError):
            TrustedMCPClient({}, 'unknown')
    asyncio.run(run())


def test_mcp_client_rejects_invalid_result(monkeypatch):
    pytest.importorskip('mcp')
    from contextlib import asynccontextmanager
    from types import SimpleNamespace
    import bittoagent.mcp_client as module

    schema = {'type': 'object'}
    tool = SimpleNamespace(name='approved', inputSchema=schema, outputSchema=schema)

    @asynccontextmanager
    async def fake_stdio(_):
        yield None, None

    class FakeSession:
        def __init__(self, *_):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            pass
        async def initialize(self):
            pass
        async def list_tools(self):
            return SimpleNamespace(tools=[tool])
        async def call_tool(self, *_):
            return SimpleNamespace(isError=False, structuredContent=['not an object'])

    monkeypatch.setattr(module, 'stdio_client', fake_stdio)
    monkeypatch.setattr(module, 'ClientSession', FakeSession)
    digest = module.schema_digest({'input': schema, 'output': schema})
    client = module.TrustedMCPClient({'local': module.TrustedServer('unused', (), {'approved': digest})}, 'local')
    with pytest.raises(ValueError, match='invalid result'):
        asyncio.run(client.call('approved', {}))
