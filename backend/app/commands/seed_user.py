import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import get_seed_settings
from app.infrastructure.db import create_engine
from app.infrastructure.models import User
from app.services.passwords import PasswordService
from app.services.users import UserService
from app.usecases.seed_user import SeedUserUseCase


async def seed_user(
    session: AsyncSession,
    email: str,
    password: str,
) -> tuple[User, bool]:
    users = UserService(session)
    result = await SeedUserUseCase(users, PasswordService()).execute(email, password)
    return result.user, result.created


async def main() -> None:
    settings = get_seed_settings()
    engine = create_engine(settings.database_url)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        _user, created = await seed_user(
            session,
            str(settings.test_user_email),
            settings.test_user_password,
        )
    await engine.dispose()
    print("created" if created else "already_exists")


if __name__ == "__main__":
    asyncio.run(main())
