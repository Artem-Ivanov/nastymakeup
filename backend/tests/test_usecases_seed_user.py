from unittest.mock import AsyncMock, Mock

from app.infrastructure.models import User
from app.services.passwords import PasswordService
from app.services.users import UserService
from app.usecases.seed_user import SeedResult, SeedUserUseCase


def user_service_mock(user: User | None) -> Mock:
    users = Mock(spec=UserService)
    users.get_by_email = AsyncMock(return_value=user)
    users.create = AsyncMock()
    return users


def password_service_mock(hash_value: str = "encoded-password") -> Mock:
    passwords = Mock(spec=PasswordService)
    passwords.hash.return_value = hash_value
    return passwords


async def test_seed_creates_missing_user_with_hash(active_user: User) -> None:
    users = user_service_mock(None)
    users.create.return_value = active_user
    passwords = password_service_mock()

    result = await SeedUserUseCase(users, passwords).execute(
        "test@example.com",
        "local-test-password",
    )

    assert result == SeedResult(user=active_user, created=True)
    users.create.assert_awaited_once_with("test@example.com", "encoded-password")


async def test_seed_returns_existing_user_without_update(active_user: User) -> None:
    users = user_service_mock(active_user)

    result = await SeedUserUseCase(users, password_service_mock()).execute(
        "TEST@example.com",
        "local-test-password",
    )

    assert result == SeedResult(user=active_user, created=False)
    users.create.assert_not_awaited()
