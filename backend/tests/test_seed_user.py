from sqlalchemy.ext.asyncio import AsyncSession

from app.commands.seed_user import seed_user


async def test_seed_user_is_idempotent(session: AsyncSession) -> None:
    first, created_first = await seed_user(
        session,
        "test@example.com",
        "local-test-password",
    )
    second, created_second = await seed_user(
        session,
        "TEST@example.com",
        "local-test-password",
    )

    assert first.id == second.id
    assert created_first is True
    assert created_second is False


async def test_seed_user_hashes_password(session: AsyncSession) -> None:
    user, _created = await seed_user(
        session,
        "test@example.com",
        "local-test-password",
    )

    assert user.password_hash != "local-test-password"
    assert user.password_hash.startswith("$argon2")
