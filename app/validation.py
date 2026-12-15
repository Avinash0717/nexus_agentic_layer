from app.catalog import CATALOG
ALLOWED={
("tasks","create"):{"title","description","priority","due_date"},("tasks","update"):{"id","title","description","priority","due_date","completed"},("tasks","delete"):{"id"},
("notes","create"):{"title","content"},("notes","update"):{"id","title","content"},("notes","delete"):{"id"},
("calendar","create"):{"title","description","start_at","end_at"},("calendar","update"):{"id","title","description","start_at","end_at"},("calendar","delete"):{"id"},
("inventory","create"):{"name","description","category_id","quantity","unit"},("inventory","update"):{"id","name","description","category_id","quantity","unit"},("inventory","delete"):{"id"},
("inventory","create_category"):{"name"},("inventory","delete_category"):{"category_id"}}
REQUIRED={("tasks","create"):{"title"},("notes","create"):{"title","content"},("calendar","create"):{"title","start_at","end_at"},("inventory","create"):{"name","unit"},("inventory","create_category"):{"name"}}
def validate(a):
 t,v,p=a["tool_id"],a["action"],a.get("payload",{})
 if t=="canvas" and v=="list_tools" and not p:return
 if v=="attach" and t in CATALOG and not p:return
 if v=="list" and t in CATALOG and not p:return
 if t=="canvas" and v in ("remove","reposition"):
  if not a.get("canvas_tool_id"):raise ValueError("Canvas tool instance id required")
  if v=="reposition" and not isinstance(p.get("position"),dict):raise ValueError("position object required")
  return
 if v not in CATALOG.get(t,{}).get("actions",[]):raise ValueError("Unsupported tool action")
 allowed=ALLOWED.get((t,v),set())
 if set(p)-allowed:raise ValueError("Unexpected payload fields")
 if REQUIRED.get((t,v),set())-set(p):raise ValueError("Missing required payload fields")
 if v in ("update","delete") and not p.get("id") and not (t=="inventory" and v=="delete"):raise ValueError("Record id required")
 if t=="inventory" and v=="delete_category" and not p.get("category_id"):raise ValueError("Category id required")
 if t=="tasks" and p.get("priority") not in (None,"low","medium","high"):raise ValueError("Invalid priority")
 if t=="inventory" and p.get("quantity") is not None and p["quantity"]<0:raise ValueError("Quantity must be non-negative")
