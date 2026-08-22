from fastapi import APIRouter, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.views.dependencies import SessionDependency
from app.views.errors import ApiException

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def readiness(session: SessionDependency) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise ApiException(status.HTTP_503_SERVICE_UNAVAILABLE, "DATABASE_UNAVAILABLE") from error
    return {"status": "ready"}

