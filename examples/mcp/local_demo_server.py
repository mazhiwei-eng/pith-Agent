"""Offline MCP demo server. Stdio is reserved for protocol messages."""

import asyncio

from mcp.server import MCPServer

app = MCPServer("local-demo")


@app.tool(description="Add two integers locally, without network access.")
def demo_add(a: int, b: int) -> str:
    return str(a + b)


@app.tool(description="Echo text locally to verify MCP communication.")
def demo_echo(text: str) -> str:
    return f"ECHO: {text}"


if __name__ == "__main__":
    asyncio.run(app.run_stdio_async())
