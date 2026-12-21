"""Central error-handling middleware: maps AppError / validation / HTTP
errors to the documented ErrorResponse shape. Unexpected errors become a
generic 500; stack traces and internals are never exposed."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.dto.common import ErrorResponse
from app.errors.app_error import AppError

logger = logging.getLogger(__name__)


def _body(code: str, message: str, correlation_id: str | None) -> dict[str, object]:
    return ErrorResponse(code=code, message=message, correlation_id=correlation_id).model_dump()


def _correlation_id(request: Request, fallback: str | None = None) -> str | None:
    return getattr(request.state, "correlation_id", None) or fallback


async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # registered only for AppError
    if exc.status_code >= 500:
        logger.error("AppError %s: %s", exc.code, exc.message, exc_info=exc.cause)
    return JSONResponse(
        status_code=exc.status_code,
        content=_body(exc.code, exc.message, _correlation_id(request, exc.correlation_id)),
    )


async def validation_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # registered only for it
    return JSONResponse(
        status_code=422,
        content=_body("VALIDATION_ERROR", "Request validation failed", _correlation_id(request)),
    )


async def http_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # registered only for it
    code = {401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND"}.get(
        exc.status_code, "HTTP_ERROR"
    )
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return JSONResponse(
        status_code=exc.status_code,
        content=_body(code, message, _correlation_id(request)),
    )


async def unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error")
    return JSONResponse(
        status_code=500,
        content=_body("INTERNAL_ERROR", "Unexpected internal error", _correlation_id(request)),
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unhandled_handler)
