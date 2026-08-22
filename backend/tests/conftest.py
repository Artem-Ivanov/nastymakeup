from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.infrastructure.db import get_session
from app.infrastructure.models import Base, User
from app.infrastructure.user_repository import create_user
from app.main import create_app
from app.services.passwords import hash_password


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as database_session:
        yield database_session

    await engine.dispose()


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_secret="local-test-secret-with-at-least-32-characters",
        jwt_ttl_minutes=30,
        cookie_secure=False,
    )


@pytest.fixture
async def active_user(session: AsyncSession) -> User:
    return await create_user(
        session,
        "test@example.com",
        hash_password("local-test-password"),
    )


@pytest.fixture
def app(session: AsyncSession, settings: Settings) -> FastAPI:
    application = create_app()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield session

    application.dependency_overrides[get_session] = override_session
    application.dependency_overrides[get_settings] = lambda: settings
    return application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as api_client:
        yield api_client


@pytest.fixture
async def authenticated_client(
    client: AsyncClient,
    active_user: User,
) -> AsyncClient:
    response = await client.post(
        "/api/auth/login",
        json={"email": active_user.email, "password": "local-test-password"},
    )
    assert response.status_code == 200
    return client
