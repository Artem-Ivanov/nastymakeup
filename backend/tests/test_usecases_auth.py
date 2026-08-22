from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.infrastructure.models import User
from app.services.passwords import PasswordService
from app.services.tokens import InvalidSessionToken, TokenService
from app.services.users import UserService
from app.usecases.auth import (
    GetCurrentUserUseCase,
    InvalidCredentials,
    LoginUseCase,
    Unauthorized,
)


def user_service_mock(user: User | None) -> Mock:
    users = Mock(spec=UserService)
    users.get_by_email = AsyncMock(return_value=user)
    users.get_by_id = AsyncMock(return_value=user)
    return users


def password_service_mock(valid: bool = True) -> Mock:
    passwords = Mock(spec=PasswordService)
    passwords.verify.return_value = valid
    passwords.verify_dummy.return_value = None
    return passwords


def token_service_mock(token: str = "session-token") -> Mock:
    tokens = Mock(spec=TokenService)
    tokens.create.return_value = token
    tokens.decode.return_value = uuid4()
    return tokens


async def test_login_usecase_returns_user_and_session_token(active_user: User) -> None:
    users = user_service_mock(active_user)
    passwords = password_service_mock(valid=True)
    tokens = token_service_mock()
    usecase = LoginUseCase(users, passwords, tokens, ttl_seconds=1800)

    result = await usecase.execute("test@example.com", "local-test-password")

    assert result.user == active_user
    assert result.token == "session-token"
    assert result.max_age == 1800
    tokens.create.assert_called_once_with(active_user.id)


async def test_unknown_user_runs_dummy_verify_and_raises() -> None:
    users = user_service_mock(None)
    passwords = password_service_mock(valid=False)
    usecase = LoginUseCase(users, passwords, token_service_mock(), 1800)

    with pytest.raises(InvalidCredentials):
        await usecase.execute("missing@example.com", "wrong-password")

    passwords.verify_dummy.assert_called_once_with("wrong-password")


async def test_wrong_password_is_rejected(active_user: User) -> None:
    passwords = password_service_mock(valid=False)
    usecase = LoginUseCase(
        user_service_mock(active_user),
        passwords,
        token_service_mock(),
        1800,
    )

    with pytest.raises(InvalidCredentials):
        await usecase.execute(active_user.email, "wrong-password")


async def test_inactive_user_is_rejected(active_user: User) -> None:
    active_user.is_active = False
    passwords = password_service_mock()
    usecase = LoginUseCase(
        user_service_mock(active_user),
        passwords,
        token_service_mock(),
        1800,
    )

    with pytest.raises(InvalidCredentials):
        await usecase.execute(active_user.email, "local-test-password")

    passwords.verify.assert_called_once_with("local-test-password", active_user.password_hash)


async def test_get_current_user_returns_active_user(active_user: User) -> None:
    users = user_service_mock(active_user)
    tokens = token_service_mock()

    result = await GetCurrentUserUseCase(users, tokens).execute("session-token")

    assert result == active_user
    users.get_by_id.assert_awaited_once_with(tokens.decode.return_value)


async def test_get_current_user_rejects_malformed_token() -> None:
    tokens = token_service_mock()
    tokens.decode.side_effect = InvalidSessionToken

    with pytest.raises(Unauthorized):
        await GetCurrentUserUseCase(user_service_mock(None), tokens).execute("bad-token")


async def test_get_current_user_rejects_missing_user() -> None:
    with pytest.raises(Unauthorized):
        await GetCurrentUserUseCase(
            user_service_mock(None),
            token_service_mock(),
        ).execute("session-token")
