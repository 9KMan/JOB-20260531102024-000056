import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_email_requires_api_key(client: AsyncClient):
    response = await client.post("/api/v1/notify/email", json={
        "to": "test@example.com",
        "subject": "Test",
    })
    assert response.status_code == 401