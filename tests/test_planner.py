from app.planner import rule_plan
def test_task_creation_intent():
    summary,actions=rule_plan("Create a task to finish the report",[{"id":4,"tool_id":"tasks"}])
    assert actions[0]["tool_id"]=="tasks" and actions[0]["payload"]["title"]=="finish the report"
def test_attach_notes_intent():
    _,actions=rule_plan("Add notes to this canvas",[])
    assert actions[0]["action"]=="attach" and actions[0]["tool_id"]=="notes"
def test_list_inventory_intent():
    _,actions=rule_plan("Show my inventory",[{"id":8,"tool_id":"inventory"}])
    assert actions[0]["action"]=="list" and actions[0]["tool_id"]=="inventory"
def test_unknown_prompt_asks_for_clarification():
    _,actions=rule_plan("Make everything better",[])
    assert actions==[]
