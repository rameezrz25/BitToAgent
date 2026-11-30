"""Optional stdio MCP server. Start explicitly with python -m bittoagent.mcp_server."""

from mcp.server.fastmcp import FastMCP

from bittoagent.tools import DecodeInput, DecodeResult, LogInput, LogResult, decode_register, parse_uart_log

server = FastMCP('BitToAgent synthetic UART')


@server.tool()
def decode_register_tool(value: int) -> DecodeResult:
    """Decode the fictional 8-bit UART STATUS register."""
    return decode_register(DecodeInput(value=value))


@server.tool()
def parse_uart_log_tool(text: str) -> LogResult:
    """Parse synthetic lines formatted '[LEVEL] UART: message'."""
    return parse_uart_log(LogInput(text=text))


@server.resource('bittoagent://fixtures/uart-status')
def uart_status() -> str:
    """Approved fictional UART register documentation."""
    return ('Synthetic UART STATUS: bit 0 RX_READY means a byte is available; '
            'bit 1 OVERRUN means data arrived before the previous byte was read. '
            'This fictional fixture does not describe physical hardware.')


@server.prompt()
def uart_diagnostic(symptom: str) -> str:
    """Prepare a diagnostic prompt without executing any tools."""
    return ('Diagnose the fictional UART symptom using the supplied evidence. '
            'Distinguish facts from assumptions and do not assume real hardware: ' + symptom)


if __name__ == '__main__':
    server.run(transport='stdio')
