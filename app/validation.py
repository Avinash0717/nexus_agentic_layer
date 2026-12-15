from app.catalog import CATALOG

ALLOWED = {
    ("tasks", "create"): {"title", "description", "priority", "due_date"},
    ("tasks", "update"): {"id", "title", "description", "priority", "due_date", "completed"},
    ("tasks", "delete"): {"id"},
    ("notes", "create"): {"title", "content"},
    ("notes", "update"): {"id", "title", "content"},
    ("notes", "delete"): {"id"},
    ("calendar", "create"): {"title", "description", "start_at", "end_at"},
    ("calendar", "update"): {"id", "title", "description", "start_at", "end_at"},
    ("calendar", "delete"): {"id"},
    ("inventory", "create"): {"name", "description", "category_id", "quantity", "unit"},
    ("inventory", "update"): {"id", "name", "description", "category_id", "quantity", "unit"},
    ("inventory", "delete"): {"id"},
    ("inventory", "create_category"): {"name"},
    ("inventory", "delete_category"): {"category_id"},
}
REQUIRED = {
    ("tasks", "create"): {"title"},
    ("notes", "create"): {"title", "content"},
    ("calendar", "create"): {"title", "start_at", "end_at"},
    ("inventory", "create"): {"name", "unit"},
    ("inventory", "create_category"): {"name"},
}

def validate(action):
    if not isinstance(action, dict):
        raise ValueError("Action must be an object")
    tool_id = action.get("tool_id")
    operation = action.get("action")
    payload = action.get("payload", {})
    if not isinstance(payload, dict):
        raise ValueError("Action payload must be an object")

    if tool_id == "canvas" and operation == "list_tools" and not payload:
        return
    if operation == "attach" and tool_id in CATALOG and not payload:
        return
    if operation == "list" and tool_id in CATALOG and not payload:
        return
    if tool_id == "canvas" and operation in ("remove", "reposition"):
        if not action.get("canvas_tool_id"):
            raise ValueError("Canvas tool instance id required")
        if operation == "reposition":
            position = payload.get("position")
            if not isinstance(position, dict) or not all(isinstance(position.get(k), (int, float)) for k in ("x", "y")):
                raise ValueError("position must contain numeric x and y")
        return

    if operation not in CATALOG.get(tool_id, {}).get("actions", []):
        raise ValueError("Unsupported tool action")
    allowed = ALLOWED.get((tool_id, operation), set())
    if set(payload) - allowed:
        raise ValueError("Unexpected payload fields")
    if REQUIRED.get((tool_id, operation), set()) - set(payload):
        raise ValueError("Missing required payload fields")
    if operation in ("update", "delete") and not payload.get("id") and not (tool_id == "inventory" and operation == "delete"):
        raise ValueError("Record id required")
    if tool_id == "inventory" and operation == "delete_category" and not payload.get("category_id"):
        raise ValueError("Category id required")
    if tool_id == "tasks" and payload.get("priority") not in (None, "low", "medium", "high"):
        raise ValueError("Invalid priority")
    if tool_id == "inventory" and payload.get("quantity") is not None:
        quantity = payload["quantity"]
        if not isinstance(quantity, (int, float)) or quantity < 0:
            raise ValueError("Quantity must be a non-negative number")
