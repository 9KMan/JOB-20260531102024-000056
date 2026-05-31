import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_keys_requires_api_key(client: AsyncClient):
    response = await client.get("/api/v1/keys")
    assert response.status_code == 401