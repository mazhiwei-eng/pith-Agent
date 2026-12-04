# Local MCP demo

This example uses the project's installed MCP Python SDK and Stdio transport.
It provides `demo_add(a, b)` and `demo_echo(text)` without network access or keys.

The workspace `.mcp.json` points to this checkout's virtual environment and
server script. Update its absolute paths if you move the project. This config
is ignored by Git; the server scripts can be shared separately.

From the project root, verify actual subprocess communication:

```powershell
uv run python examples/mcp/verify_demo.py
```

Restart the TUI with `npm start`. Its backend loads `.mcp.json` before handling
a request. Ask it to use `demo_add` to calculate 18 + 24 and then use `demo_echo`
to echo a message. Actual tool selection is made by the model.

The client launches the server automatically; do not start it manually in a
separate terminal. Server stdout carries MCP protocol messages, so send any
additional server logs to stderr. The verification script is a separate client
and may print normally.
