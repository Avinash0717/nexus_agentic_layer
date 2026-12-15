import pytest
from app.validation import validate

def test_valid_task_create():
    validate({"tool_id": "tasks", "action": "create", "payload": {"title": "Finish report", "priority": "high"}})

def test_unknown_tool():
    with pytest.raises(ValueError):
        validate({"tool_id": "pomodoro", "action": "create", "payload": {}})

def test_missing_record_id():
    with pytest.raises(ValueError):
        validate({"tool_id": "tasks", "action": "delete", "payload": {}})

def test_inventory_delete_requires_id():
    with pytest.raises(ValueError):
        validate({"tool_id": "inventory", "action": "delete", "payload": {}})

def test_unknown_payload_field():
    with pytest.raises(ValueError):
        validate({"tool_id": "tasks", "action": "create", "payload": {"title": "x", "shell": "bad"}})

def test_invalid_priority():
    with pytest.raises(ValueError):
        validate({"tool_id": "tasks", "action": "create", "payload": {"title": "x", "priority": "urgent"}})

def test_negative_inventory_quantity():
    with pytest.raises(ValueError):
        validate({"tool_id": "inventory", "action": "create", "payload": {"name": "x", "unit": "pcs", "quantity": -2}})

def test_non_object_payload_rejected():
    with pytest.raises(ValueError):
        validate({"tool_id": "tasks", "action": "create", "payload": []})
