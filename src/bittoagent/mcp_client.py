"""Explicitly configured stdio MCP client with pinned tool schemas."""

from dataclasses import dataclass
import hashlib
import json
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPTrustError(ValueError):
    """A server, tool, or schema is not explicitly trusted."""


def schema_digest(schema: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(schema, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


@dataclass(frozen=True)
class TrustedServer:
    command: str
    args: tuple[str, ...]
    tools: dict[str, str]  # tool name -> SHA-256 of reviewed input and output schemas


class TrustedMCPClient:
    def __init__(self, servers: dict[str, TrustedServer], server_name: str):
        if server_name not in servers:
            raise MCPTrustError('Unknown server; review its configuration first')
        self.server = servers[server_name]

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in self.server.tools:
            raise MCPTrustError('Tool is not approved')
        parameters = StdioServerParameters(command=self.server.command, args=list(self.server.args))
        error = None
        output = None
        async with stdio_client(parameters) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                matches = [tool for tool in tools if tool.name == name]
                if (len(matches) != 1 or not matches[0].outputSchema
                        or schema_digest({'input': matches[0].inputSchema, 'output': matches[0].outputSchema}) != self.server.tools[name]):
                    error = MCPTrustError('Tool schema changed or tool unavailable; review required')
                else:
                    try:
                        result = await session.call_tool(name, arguments)
                        if result.isError or not isinstance(result.structuredContent, dict):
                            raise ValueError('MCP tool returned an error or invalid structured result')
                        output = result.structuredContent
                    except Exception as exc:
                        error = ValueError('MCP tool failed or returned an invalid result')
                        error.__cause__ = exc
        if error:
            raise error
        return output
