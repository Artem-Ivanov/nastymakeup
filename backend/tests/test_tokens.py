from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import time_machine

from app.config import Settings
from app.services.tokens import (
    InvalidSessionToken,
    create_session_token,
    decode_session_token,
)


def test_session_token_round_trip(settings: Settings) -> None:
    user_id = uuid4()
    token = create_session_token(user_id, settings)

    assert decode_session_token(token, settings) == user_id


def test_expired_token_is_rejected(settings: Settings) -> None:
    issued_at = datetime.now(UTC)
    with time_machine.travel(issued_at, tick=False):
        token = create_session_token(uuid4(), settings)

    expired_at = issued_at + timedelta(minutes=settings.jwt_ttl_minutes + 1)
    with (
        time_machine.travel(expired_at, tick=False),
        pytest.raises(InvalidSessionToken),
    ):
        decode_session_token(token, settings)


def test_malformed_token_is_rejected(settings: Settings) -> None:
    with pytest.raises(InvalidSessionToken):
        decode_session_token("not-a-jwt", settings)
