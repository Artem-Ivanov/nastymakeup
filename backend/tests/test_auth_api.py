from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.infrastructure.models import User


async def test_login_sets_http_only_cookie(client: AsyncClient, active_user: User) -> None:
    response = await client.post(
        "/api/auth/login",
        json={"email": active_user.email, "password": "local-test-password"},
    )

    assert response.status_code == 200
    assert response.json() == {"id": str(active_user.id), "email": active_user.email}
    cookie = response.headers["set-cookie"]
    assert "nasty_session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie


async def test_login_sets_secure_cookie_in_production(
    client: AsyncClient,
    active_user: User,
    settings: Settings,
) -> None:
    settings.cookie_secure = True

    response = await client.post(
        "/api/auth/login",
        json={"email": active_user.email, "password": "local-test-password"},
    )

    assert response.status_code == 200
    assert "Secure" in response.headers["set-cookie"]


async def test_invalid_login_uses_stable_error_code(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/login",
        json={"email": "missing@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json() == {"code": "INVALID_CREDENTIALS"}


async def test_invalid_login_payload_uses_stable_error_code(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/login",
        json={"email": "not-an-email", "password": ""},
    )

    assert response.status_code == 422
    assert response.json() == {"code": "VALIDATION_ERROR"}


async def test_wrong_password_uses_same_error(client: AsyncClient, active_user: User) -> None:
    response = await client.post(
        "/api/auth/login",
        json={"email": active_user.email, "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json() == {"code": "INVALID_CREDENTIALS"}


async def test_me_and_logout_flow(
    authenticated_client: AsyncClient,
    active_user: User,
) -> None:
    me = await authenticated_client.get("/api/auth/me")
    logout = await authenticated_client.post("/api/auth/logout")

    assert me.status_code == 200
    assert me.json() == {"id": str(active_user.id), "email": active_user.email}
    assert logout.status_code == 204
    assert "Max-Age=0" in logout.headers["set-cookie"]

    after_logout = await authenticated_client.get("/api/auth/me")
    assert after_logout.status_code == 401
    assert after_logout.json() == {"code": "UNAUTHORIZED"}


async def test_me_rejects_missing_cookie(client: AsyncClient) -> None:
    response = await client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"code": "UNAUTHORIZED"}


async def test_me_rejects_invalid_cookie(client: AsyncClient) -> None:
    client.cookies.set("nasty_session", "not-a-jwt")
    response = await client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"code": "UNAUTHORIZED"}


async def test_inactive_user_cannot_login(
    client: AsyncClient,
    active_user: User,
    session: AsyncSession,
) -> None:
    active_user.is_active = False
    await session.commit()

    response = await client.post(
        "/api/auth/login",
        json={"email": active_user.email, "password": "local-test-password"},
    )

    assert response.status_code == 401
    assert response.json() == {"code": "INVALID_CREDENTIALS"}


async def test_inactive_user_session_is_rejected(
    authenticated_client: AsyncClient,
    active_user: User,
    session: AsyncSession,
) -> None:
    active_user.is_active = False
    await session.commit()

    response = await authenticated_client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"code": "UNAUTHORIZED"}
