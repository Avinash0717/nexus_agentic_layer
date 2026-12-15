import httpx
class LoomAPIError(RuntimeError):
    def __init__(self, message, status_code=None, details=None):
        super().__init__(message); self.status_code=status_code; self.details=details
class LoomClient:
    def __init__(self, base_url, token, timeout=20):
        self.client=httpx.AsyncClient(base_url=base_url.rstrip("/"),timeout=timeout,headers={"Authorization":f"Bearer {token}","Accept":"application/json"})
    async def close(self): await self.client.aclose()
    async def request(self,method,path,**kwargs):
        r=await self.client.request(method,path,**kwargs)
        if r.is_error:
            try: detail=r.json()
            except ValueError: detail=r.text[:1000]
            raise LoomAPIError(f"Loom API returned HTTP {r.status_code}",r.status_code,detail)
        if r.status_code==204 or not r.content: return None
        try: return r.json()
        except ValueError: return r.text
