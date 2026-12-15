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
        t=re.search(r"\b(tasks?|notes?|calendar|inventory)\b",q).group(1).rstrip("s")
        t={"task":"tasks","note":"notes"}.get(t,t)
        return f"Attach {t}.",[{"tool_id":t,"action":"attach","payload":{}}]
    for t,words in {"tasks":["tasks","todos"],"notes":["notes"],"calendar":["calendar","events"],"inventory":["inventory","stock"]}.items():
        if any(w in q for w in words) and any(w in q for w in ("list","show","view")):
            return f"List {t}.",[{"tool_id":t,"action":"list","canvas_tool_id":existing.get(t),"payload":{}}]
    return "Clarification needed.",[]
async def plan(message,canvas_id,cid,instances,history,settings):
    summary,actions=rule_plan(message,instances); model="rules"
    if settings.gemini_api_key:
        try:
            from google import genai
            from google.genai import types
            client=genai.Client(api_key=settings.gemini_api_key)
            prompt={"catalog":CATALOG,"canvas_tools":instances,"history":history[-10:],"message":message}
            response=await client.aio.models.generate_content(model=settings.gemini_model,contents="Plan Loom actions. Return JSON {assistant_message, actions}; each action uses catalog tool_id/action, canvas_tool_id, payload. Do not invent IDs or required data. Deletes require confirmation. Context:"+json.dumps(prompt),config=types.GenerateContentConfig(response_mime_type="application/json"))
            data=json.loads(response.text); summary=data.get("assistant_message",summary); actions=data.get("actions",[]); model=settings.gemini_model
        except Exception: model="rules_fallback"
    out=[]
    for a in actions[:10]:
        if a.get("tool_id") not in CATALOG: continue
        a.setdefault("payload",{}); a["requires_confirmation"]=a.get("action")=="delete" or a.get("action")=="remove"
        a["id"]=str(uuid4()); out.append(a)
    return {"plan_id":str(uuid4()),"canvas_id":canvas_id,"conversation_id":cid,"assistant_message":summary,"intent_summary":summary,"actions":out,"requires_confirmation":any(a["requires_confirmation"] for a in out),"model_used":model,"created_at":datetime.now(timezone.utc).isoformat()}
