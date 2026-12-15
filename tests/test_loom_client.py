import pytest
from app.loom_client import LoomClient
@pytest.mark.asyncio
async def test_client_preserves_api_prefix_and_bearer_header():
    c=LoomClient("http://localhost:8000/api/v1","opaque-token")
    assert str(c.client.base_url)=="http://localhost:8000/api/v1/"
    assert c.client.headers["authorization"]=="Bearer opaque-token"
    await c.close()
