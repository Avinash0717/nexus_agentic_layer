from datetime import datetime,timezone,timedelta
from uuid import uuid4
class Sessions:
    def __init__(self,ttl=180): self.ttl=timedelta(minutes=ttl); self.data={}
    def purge(self):
        now=datetime.now(timezone.utc)
        for k,v in list(self.data.items()):
            if now-v["at"]>self.ttl: self.data.pop(k,None)
    def get(self,cid=None):
        self.purge(); cid=cid or str(uuid4())
        self.data.setdefault(cid,{"messages":[],"plans":{},"at":datetime.now(timezone.utc)})
        return cid
    def add(self,cid,role,content):
        s=self.data[cid]; s["messages"].append({"role":role,"content":content}); s["messages"]=s["messages"][-20:]; s["at"]=datetime.now(timezone.utc)
    def save(self,cid,pid,plan): self.data[cid]["plans"][pid]=plan; self.data[cid]["at"]=datetime.now(timezone.utc)
