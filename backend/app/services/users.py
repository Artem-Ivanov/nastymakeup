from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.models import User
from app.infrastructure.user_repository import create_user, get_user_by_email, get_user_by_id

__all__ = ["User", "UserService"]


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> User | None:
        return await get_user_by_email(self._session, email)

    async def get_by_id(self, user_id: UUID) -> User | None:
        return await get_user_by_id(self._session, user_id)

    async def create(self, email: str, password_hash: str) -> User:
        return await create_user(self._session, email, password_hash)
