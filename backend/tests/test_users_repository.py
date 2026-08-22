import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.user_repository import create_user, get_user_by_email


async def test_email_is_normalized_and_unique(session: AsyncSession) -> None:
    first = await create_user(session, "  Test@Example.com ", "hash-one")
    found = await get_user_by_email(session, "test@example.com")

    assert first.email == "test@example.com"
    assert found is not None
    assert found.id == first.id


async def test_duplicate_normalized_email_is_rejected(session: AsyncSession) -> None:
    await create_user(session, "test@example.com", "hash-one")

    with pytest.raises(IntegrityError):
        await create_user(session, "TEST@example.com", "hash-two")
