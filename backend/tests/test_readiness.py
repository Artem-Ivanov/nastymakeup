from unittest.mock import AsyncMock

from httpx import AsyncClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession


async def test_readiness_executes_database_query(client: AsyncClient) -> None:
    response = await client.get("/api/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


async def test_readiness_reports_database_failure(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    session.execute = AsyncMock(  # type: ignore[method-assign]
        side_effect=OperationalError("SELECT 1", {}, RuntimeError("database unavailable"))
    )

    response = await client.get("/api/health/ready")

    assert response.status_code == 503
    assert response.json() == {"code": "DATABASE_UNAVAILABLE"}

