import json,re
from uuid import uuid4
from datetime import datetime,timezone
from app.catalog import CATALOG

def rule_plan(message,instances):
 q=message.lower(); existing={x.get("tool_id"):x.get("id") for x in instances}
 m=re.search(r"\b(?:create|add|make)\s+(?:a\s+)?task\s+(?:to\s+)?(.+)",message,re.I)
 if m:return "Create a task.",[{"tool_id":"tasks","action":"create","canvas_tool_id":existing.get("tasks"),"payload":{"title":m.group(1).strip().rstrip("."),"priority":"medium"}}]
 m=re.search(r"\b(?:create|write|save)\s+(?:a\s+)?note\s+(?:about\s+)?(.+)",message,re.I)
 if m:return "Create a note.",[{"tool_id":"notes","action":"create","canvas_tool_id":existing.get("notes"),"payload":{"title":m.group(1).strip(),"content":""}}]
 if re.search(r"\b(add|attach)\s+(tasks?|notes?|calendar|inventory)\b",q):
  t=re.search(r"\b(tasks?|notes?|calendar|inventory)\b",q).group(1).rstrip("s");t={"task":"tasks","note":"notes"}.get(t,t)
  return f"Attach {t}.",[{"tool_id":t,"action":"attach","payload":{}}]
 if re.search(r"\b(show|list|what are)\b.*\b(tools|canvas tools)\b",q):return "List canvas tools.",[{"tool_id":"canvas","action":"list_tools","payload":{}}]
 for t,words in {"tasks":["tasks","todos"],"notes":["notes"],"calendar":["calendar","events"],"inventory":["inventory","stock"]}.items():
  if any(w in q for w in words) and any(w in q for w in ("list","show","view")):
   return f"List {t}.",[{"tool_id":t,"action":"list","canvas_tool_id":existing.get(t),"payload":{}}]
 return "Clarification needed.",[]

async def plan(message,canvas_id,cid,instances,history,settings):
 summary,actions=rule_plan(message,instances);model="rules"
 if settings.gemini_api_key:
  try:
   from google import genai
   from google.genai import types
   client=genai.Client(api_key=settings.gemini_api_key)
   schemas={
    "tasks":{"create":{"required":["title"],"optional":["description","priority: low|medium|high","due_date: YYYY-MM-DD"]},"update":{"required":["id"],"optional":["title","description","priority","due_date","completed"]},"delete":{"required":["id"]},"list":{}},
    "notes":{"create":{"required":["title","content"]},"update":{"required":["id"],"optional":["title","content"]},"delete":{"required":["id"]},"list":{}},
    "calendar":{"create":{"required":["title","start_at","end_at"],"optional":["description"],"datetime_format":"ISO-8601"},"update":{"required":["id"],"optional":["title","description","start_at","end_at"]},"delete":{"required":["id"]},"list":{}},
    "inventory":{"create":{"required":["name","unit"],"optional":["description","category_id","quantity: non-negative number"]},"update":{"required":["id"],"optional":["name","description","category_id","quantity","unit"]},"delete":{"required":["id"]},"list":{},"create_category":{"required":["name"]},"list_categories":{},"delete_category":{"required":["category_id"]}}
   }
   context={"catalog":CATALOG,"action_schemas":schemas,"canvas_tools":instances,"history":history[-10:],"message":message}
   instruction="You are Nexus's action planner for the existing Loom app. Return JSON with assistant_message and actions. Each action must use a known catalog tool_id and allowed action, or canvas with list_tools/remove/reposition. Use exact canvas_tool_id from supplied canvas tools; never invent IDs. Every action must have tool_id, action, and payload object. Follow action_schemas exactly. If required user information is missing, ask a concise clarifying question and return no actions. A tool can be attached automatically when a data operation needs it; do not invent canvas_tool_id. Deletes and canvas remove require confirmation. For remove, use tool_id canvas, action remove, canvas_tool_id exact id. For reposition use tool_id canvas, action reposition, canvas_tool_id exact id and payload position with numeric x and y. Never claim an action succeeded; the executor reports the actual result. Context: "
   response=await client.aio.models.generate_content(model=settings.gemini_model,contents=instruction+json.dumps(context),config=types.GenerateContentConfig(response_mime_type="application/json"))
   data=json.loads(response.text);summary=data.get("assistant_message",summary);actions=data.get("actions",[]);model=settings.gemini_model
  except Exception:model="rules_fallback"
 out=[]
 for a in actions[:10]:
  t=a.get("tool_id");v=a.get("action")
  if t not in CATALOG and not (t=="canvas" and v in ("list_tools","remove","reposition")):continue
  a.setdefault("payload",{});a["requires_confirmation"]=v in ("delete","delete_category","remove");a["id"]=str(uuid4());out.append(a)
 return {"plan_id":str(uuid4()),"canvas_id":canvas_id,"conversation_id":cid,"assistant_message":summary,"intent_summary":summary,"actions":out,"requires_confirmation":any(a["requires_confirmation"] for a in out),"model_used":model,"created_at":datetime.now(timezone.utc).isoformat()}
