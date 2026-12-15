from app.validation import validate
async def canvas_tools(client,canvas_id):return await client.request("GET",f"/canvas/{canvas_id}/tools") or []
async def execute(client,canvas_id,a):
 validate(a);t,v,p=a["tool_id"],a["action"],a.get("payload",{})
 if t=="canvas" and v=="list_tools":return await canvas_tools(client,canvas_id)
 if v in ("attach","remove","reposition"):
  tools=await canvas_tools(client,canvas_id)
  match=next((x for x in tools if x.get("id")==a.get("canvas_tool_id") or (v=="attach" and x.get("tool_id")==t)),None)
  if v=="attach":
   if match:return {"already_attached":True,"canvas_tool":match}
   return await client.request("POST",f"/canvas/{canvas_id}/tools",json={"tool_id":t,"position":{"x":100,"y":100}})
  if not match:raise ValueError("Canvas tool instance not found")
  path=f"/canvas/{canvas_id}/tools/{match['id']}"
  if v=="remove":return await client.request("DELETE",path)
  return await client.request("PATCH",path,json={"position":p["position"]})
 tools=await canvas_tools(client,canvas_id);instance=a.get("canvas_tool_id") or next((x["id"] for x in tools if x.get("tool_id")==t),None)
 if not instance:raise ValueError(f"{t} tool is not on this canvas")
 base=f"/canvas/{canvas_id}/tools/{instance}";suffix={"tasks":"tasks","notes":"notes","calendar":"events","inventory":"inventory"}[t]
 if t=="inventory" and v in ("list_categories","create_category","delete_category"):
  endpoint=f"{base}/inventory/categories"
  if v=="list_categories":return await client.request("GET",endpoint)
  if v=="create_category":return await client.request("POST",endpoint,json=p)
  return await client.request("DELETE",f"{endpoint}/{p['category_id']}")
 endpoint=f"{base}/{suffix}"
 if v=="list":return await client.request("GET",endpoint)
 if v=="create":return await client.request("POST",endpoint,json=p)
 if v=="update":return await client.request("PATCH",f"{endpoint}/{p['id']}",json={k:x for k,x in p.items() if k!="id"})
 if v=="delete":return await client.request("DELETE",f"{endpoint}/{p['id']}")
 raise ValueError("Unsupported action")
