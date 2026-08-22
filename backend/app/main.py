from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.views.auth import router as auth_router
from app.views.errors import (
    ApiException,
    api_exception_handler,
    request_validation_exception_handler,
)
from app.views.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nasty Makeup API")
    app.add_exception_handler(ApiException, api_exception_handler)
    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
    app.include_router(auth_router)
    app.include_router(health_router)
    return app


app = create_app()
