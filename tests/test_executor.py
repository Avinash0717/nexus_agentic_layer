import pytest
from app.executor import execute

class FakeLoomClient:
    def __init__(self):
        self.calls = []
        self.created_tool = {"id": 21, "tool_id": "tasks", "position": {"x": 100, "y": 100}}
    async def request(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        if method == "GET" and path.endswith("/tools"):
            return []
        if method == "POST" and path.endswith("/tools"):
            return self.created_tool
        if method == "POST" and path.endswith("/tasks"):
            return {"id": 9, "title": kwargs["json"]["title"]}
        raise AssertionError(f"Unexpected request: {method} {path}")

@pytest.mark.asyncio
async def test_create_task_auto_attaches_tasks_tool():
    client = FakeLoomClient()
    result = await execute(
        client,
        5,
        {"tool_id": "tasks", "action": "create", "payload": {"title": "Finish report"}},
    )
    assert result["id"] == 9
    assert ("POST", "/canvas/5/tools", {"json": {"tool_id": "tasks", "position": {"x": 100, "y": 100}}}) in client.calls
    assert any(call[1] == "/canvas/5/tools/21/tasks" for call in client.calls)
