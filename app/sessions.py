from datetime import datetime,timezone,timedelta
from uuid import uuid4
class Sessions:
 def __init__(self,ttl=180):self.ttl=timedelta(minutes=ttl);self.data={}
 def purge(self):
  now=datetime.now(timezone.utc)
  for k,v in list(self.data.items()):
   if now-v["at"]>self.ttl:self.data.pop(k,None)
 def get(self,cid=None,owner=None):
  self.purge();cid=cid or str(uuid4())
  if cid in self.data and owner and self.data[cid].get("owner") not in (None,owner):raise PermissionError("Conversation belongs to another user")
  self.data.setdefault(cid,{"messages":[],"plans":{},"at":datetime.now(timezone.utc),"owner":owner})
  if owner:self.data[cid]["owner"]=owner
  return cid
 def add(self,cid,role,content):
  s=self.data[cid];s["messages"].append({"role":role,"content":content});s["messages"]=s["messages"][-20:];s["at"]=datetime.now(timezone.utc)
 def save(self,cid,pid,plan):self.data[cid]["plans"][pid]=plan;self.data[cid]["at"]=datetime.now(timezone.utc)
