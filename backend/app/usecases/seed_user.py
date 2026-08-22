from dataclasses import dataclass

from app.services.passwords import PasswordService
from app.services.users import User, UserService


@dataclass(frozen=True)
class SeedResult:
    user: User
    created: bool


class SeedUserUseCase:
    def __init__(self, users: UserService, passwords: PasswordService) -> None:
        self._users = users
        self._passwords = passwords

    async def execute(self, email: str, password: str) -> SeedResult:
        existing = await self._users.get_by_email(email)
        if existing is not None:
            return SeedResult(user=existing, created=False)

        user = await self._users.create(email, self._passwords.hash(password))
        return SeedResult(user=user, created=True)
