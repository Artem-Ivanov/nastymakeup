from typing import Annotated

from fastapi import Cookie, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.infrastructure.db import get_session
from app.infrastructure.models import User
from app.services.passwords import PasswordService
from app.services.tokens import TokenService
from app.services.users import UserService
from app.usecases.auth import GetCurrentUserUseCase, LoginUseCase, Unauthorized
from app.views.errors import ApiException

SessionDependency = Annotated[AsyncSession, Depends(get_session)]
SettingsDependency = Annotated[Settings, Depends(get_settings)]
SessionCookie = Annotated[str | None, Cookie(alias="nasty_session")]


def get_user_service(session: SessionDependency) -> UserService:
    return UserService(session)


UserServiceDependency = Annotated[UserService, Depends(get_user_service)]


def get_password_service() -> PasswordService:
    return PasswordService()


PasswordServiceDependency = Annotated[PasswordService, Depends(get_password_service)]


def get_token_service(settings: SettingsDependency) -> TokenService:
    return TokenService(settings)


TokenServiceDependency = Annotated[TokenService, Depends(get_token_service)]


def get_login_usecase(
    users: UserServiceDependency,
    passwords: PasswordServiceDependency,
    tokens: TokenServiceDependency,
    settings: SettingsDependency,
) -> LoginUseCase:
    return LoginUseCase(
        users,
        passwords,
        tokens,
        ttl_seconds=settings.jwt_ttl_minutes * 60,
    )


LoginUseCaseDependency = Annotated[LoginUseCase, Depends(get_login_usecase)]


def get_current_user_usecase(
    users: UserServiceDependency,
    tokens: TokenServiceDependency,
) -> GetCurrentUserUseCase:
    return GetCurrentUserUseCase(users, tokens)


CurrentUserUseCaseDependency = Annotated[
    GetCurrentUserUseCase,
    Depends(get_current_user_usecase),
]


async def get_current_user(
    usecase: CurrentUserUseCaseDependency,
    token: SessionCookie = None,
) -> User:
    if token is None:
        raise ApiException(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED")

    try:
        return await usecase.execute(token)
    except Unauthorized as error:
        raise ApiException(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED") from error


CurrentUserDependency = Annotated[User, Depends(get_current_user)]
