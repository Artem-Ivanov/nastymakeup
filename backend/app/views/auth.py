from fastapi import APIRouter, Response, status

from app.usecases.auth import InvalidCredentials
from app.views.dependencies import (
    CurrentUserDependency,
    LoginUseCaseDependency,
    SettingsDependency,
)
from app.views.errors import ApiException
from app.views.schemas import ApiErrorResponse, LoginRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=UserResponse,
    responses={status.HTTP_401_UNAUTHORIZED: {"model": ApiErrorResponse}},
)
async def login(
    payload: LoginRequest,
    response: Response,
    usecase: LoginUseCaseDependency,
    settings: SettingsDependency,
) -> UserResponse:
    try:
        result = await usecase.execute(str(payload.email), payload.password)
    except InvalidCredentials as error:
        raise ApiException(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS") from error

    response.set_cookie(
        key="nasty_session",
        value=result.token,
        max_age=result.max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return UserResponse.model_validate(result.user)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={status.HTTP_401_UNAUTHORIZED: {"model": ApiErrorResponse}},
)
async def me(user: CurrentUserDependency) -> UserResponse:
    return UserResponse.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, settings: SettingsDependency) -> Response:
    response.delete_cookie(
        key="nasty_session",
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
