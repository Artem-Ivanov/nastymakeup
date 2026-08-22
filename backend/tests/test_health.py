from httpx import ASGITransport, AsyncClient

from app.main import create_app


async def test_liveness_does_not_require_database() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=create_app()),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
