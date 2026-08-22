from dataclasses import dataclass

from app.services.passwords import PasswordService
from app.services.tokens import InvalidSessionToken, TokenService
from app.services.users import User, UserService


class InvalidCredentials(Exception):
    pass


class Unauthorized(Exception):
    pass


@dataclass(frozen=True)
class LoginResult:
    user: User
    token: str
    max_age: int


class LoginUseCase:
    def __init__(
        self,
        users: UserService,
        passwords: PasswordService,
        tokens: TokenService,
        ttl_seconds: int,
    ) -> None:
        self._users = users
        self._passwords = passwords
        self._tokens = tokens
        self._ttl_seconds = ttl_seconds

    async def execute(self, email: str, password: str) -> LoginResult:
        user = await self._users.get_by_email(email)
        if user is None:
            self._passwords.verify_dummy(password)
            raise InvalidCredentials

        password_is_valid = self._passwords.verify(password, user.password_hash)
        if not user.is_active or not password_is_valid:
            raise InvalidCredentials

        return LoginResult(
            user=user,
            token=self._tokens.create(user.id),
            max_age=self._ttl_seconds,
        )


class GetCurrentUserUseCase:
    def __init__(self, users: UserService, tokens: TokenService) -> None:
        self._users = users
        self._tokens = tokens

    async def execute(self, token: str) -> User:
        try:
            user_id = self._tokens.decode(token)
        except InvalidSessionToken as error:
            raise Unauthorized from error

        user = await self._users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise Unauthorized
        return user
