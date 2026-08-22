from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiException(Exception):
    def __init__(self, status_code: int, code: str) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code


async def api_exception_handler(_request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, ApiException):
        raise error
    return JSONResponse(status_code=error.status_code, content={"code": error.code})


async def request_validation_exception_handler(
    _request: Request,
    error: Exception,
) -> JSONResponse:
    if not isinstance(error, RequestValidationError):
        raise error
    return JSONResponse(status_code=422, content={"code": "VALIDATION_ERROR"})
