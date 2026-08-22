from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from jwt.exceptions import InvalidTokenError

from app.config import Settings

ALGORITHM = "HS256"


class InvalidSessionToken(Exception):
    pass


def create_session_token(user_id: UUID, settings: Settings) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_ttl_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_session_token(token: str, settings: Settings) -> UUID:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        subject = payload["sub"]
        if not isinstance(subject, str):
            raise InvalidSessionToken
        return UUID(subject)
    except (InvalidTokenError, KeyError, TypeError, ValueError) as error:
        raise InvalidSessionToken from error


class TokenService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create(self, user_id: UUID) -> str:
        return create_session_token(user_id, self._settings)

    def decode(self, token: str) -> UUID:
        return decode_session_token(token, self._settings)
