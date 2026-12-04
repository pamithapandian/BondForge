from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException

from bondforge.schemas.common import ErrorResponse


def install_error_handlers(app: FastAPI) -> None:
    """Return API errors using a stable JSON envelope."""
    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content=ErrorResponse(
            error="validation_error", message="Request validation failed", details=jsonable_encoder(exc.errors())
        ).model_dump())

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=ErrorResponse(
            error="http_error", message=str(exc.detail)
        ).model_dump())

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content=ErrorResponse(
            error="internal_error", message="An unexpected error occurred"
        ).model_dump())
