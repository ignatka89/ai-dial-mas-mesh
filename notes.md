# Implementation Notes

Quirks and fixes encountered during implementation that are not covered by the assignment.

---

## 1. `Response.create_single_choice()` is a synchronous context manager

**Problem:** Using `async with response.create_single_choice() as choice:` raises:
```
TypeError: 'Choice' object does not support the asynchronous context manager protocol
```

**Fix:** Use a regular synchronous `with`:
```python
with response.create_single_choice() as choice:
    ...
```

---

## 2. `PythonCodeInterpreterTool` requires async factory, not direct instantiation

**Problem:** `PythonCodeInterpreterTool()` raises:
```
TypeError: PythonCodeInterpreterTool.__init__() missing 4 required positional arguments:
  'mcp_client', 'mcp_tool_models', 'tool_name', and 'dial_endpoint'
```

**Fix:** Use the provided async class method:
```python
py_interpreter = await PythonCodeInterpreterTool.create(
    mcp_url=_PYTHON_INTERPRETER_MCP_URL,
    tool_name="execute_code",
    dial_endpoint=DIAL_ENDPOINT,
)
```

---

## 3. MCP client must be created and closed outside the `with choice` block

**Problem:** Creating `MCPClient` inside `with response.create_single_choice()` causes:
```
RuntimeError: Attempted to exit cancel scope in a different task than it was entered in
```
The `streamable_http` transport (used by MCP) requires its async context to be opened and closed within the same asyncio task scope.

**Fix:** Create the MCP client before the `with choice` block, and close it in `finally`:
```python
mcp_client = await MCPClient.create(url)
try:
    ...
    with response.create_single_choice() as choice:
        await agent.handle_request(...)
finally:
    await mcp_client.close()
```
This applies to both `WebSearchApplication` (DDG MCP client) and `CalculationsApplication` (`PythonCodeInterpreterTool` internally holds an MCP client).
