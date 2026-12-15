from app.validation import validate

async def canvas_tools(client, canvas_id):
    return await client.request("GET", f"/canvas/{canvas_id}/tools") or []

async def ensure_tool_instance(client, canvas_id, tool_id, preferred_id=None):
    tools = await canvas_tools(client, canvas_id)
    if preferred_id is not None:
        match = next((item for item in tools if item.get("id") == preferred_id and item.get("tool_id") == tool_id), None)
        if not match:
            raise ValueError("Requested canvas tool instance does not exist")
        return match["id"]
    match = next((item for item in tools if item.get("tool_id") == tool_id), None)
    if match:
        return match["id"]
    created = await client.request(
        "POST",
        f"/canvas/{canvas_id}/tools",
        json={"tool_id": tool_id, "position": {"x": 100, "y": 100}},
    )
    return created["id"]

async def execute(client, canvas_id, action):
    validate(action)
    tool_id = action["tool_id"]
    operation = action["action"]
    payload = action.get("payload", {})

    if tool_id == "canvas" and operation == "list_tools":
        return await canvas_tools(client, canvas_id)

    if tool_id == "canvas" and operation in ("remove", "reposition"):
        items = await canvas_tools(client, canvas_id)
        match = next((item for item in items if item.get("id") == action["canvas_tool_id"]), None)
        if not match:
            raise ValueError("Canvas tool instance not found")
        path = f"/canvas/{canvas_id}/tools/{match['id']}"
        if operation == "remove":
            return await client.request("DELETE", path)
        return await client.request("PATCH", path, json={"position": payload["position"]})

    if operation == "attach":
        items = await canvas_tools(client, canvas_id)
        existing = next((item for item in items if item.get("tool_id") == tool_id), None)
        if existing:
            return {"already_attached": True, "canvas_tool": existing}
        return await client.request(
            "POST",
            f"/canvas/{canvas_id}/tools",
            json={"tool_id": tool_id, "position": {"x": 100, "y": 100}},
        )

    instance_id = await ensure_tool_instance(
        client, canvas_id, tool_id, action.get("canvas_tool_id")
    )
    base = f"/canvas/{canvas_id}/tools/{instance_id}"
    suffix = {"tasks": "tasks", "notes": "notes", "calendar": "events", "inventory": "inventory"}[tool_id]

    if tool_id == "inventory" and operation in ("list_categories", "create_category", "delete_category"):
        endpoint = f"{base}/inventory/categories"
        if operation == "list_categories":
            return await client.request("GET", endpoint)
        if operation == "create_category":
            return await client.request("POST", endpoint, json=payload)
        return await client.request("DELETE", f"{endpoint}/{payload['category_id']}")

    endpoint = f"{base}/{suffix}"
    if operation == "list":
        return await client.request("GET", endpoint)
    if operation == "create":
        return await client.request("POST", endpoint, json=payload)
    if operation == "update":
        data = {key: value for key, value in payload.items() if key != "id"}
        return await client.request("PATCH", f"{endpoint}/{payload['id']}", json=data)
    if operation == "delete":
        return await client.request("DELETE", f"{endpoint}/{payload['id']}")
    raise ValueError("Unsupported action")
