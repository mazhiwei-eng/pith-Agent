"""Verify real Stdio discovery and calls, without an LLM or API key."""

import asyncio
from pathlib import Path

from pith_coding.mcp import MCPClientManager


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    manager = MCPClientManager.from_config_file(root / ".mcp.json")
    try:
        tools = {tool.name: tool for tool in await manager.connect_all()}
        print("Discovered:", ", ".join(sorted(tools)))

        result = await tools["demo_add"].execute({"a": 18, "b": 24})
        assert result.ok and result.data == "42", result
        print("demo_add(18, 24):", result.data)

        result = await tools["demo_echo"].execute({"text": "Hello MCP"})
        assert result.ok and result.data == "ECHO: Hello MCP", result
        print("demo_echo:", result.data)

        result = await tools["demo_add"].execute({"a": 18})
        assert not result.ok, "Server should reject missing required argument b"
        print("Missing required argument: rejected by server")
    finally:
        await manager.close_all()


if __name__ == "__main__":
    asyncio.run(main())
