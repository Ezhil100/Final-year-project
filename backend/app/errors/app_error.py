"""Centralized application errors (backend-architecture skill §9).
Services raise these; middleware renders them against the documented
ErrorResponse schema. Raw internal details are never sent to clients."""

from __future__ import annotations


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 500,
        correlation_id: str | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.correlation_id = correlation_id
        self.cause = cause


class ValidationAppError(AppError):
    def __init__(self, message: str = "Request validation failed") -> None:
        super().__init__(code="VALIDATION_ERROR", message=message, status_code=422)


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(code="NOT_FOUND", message=message, status_code=404)


class DatabaseError(AppError):
    def __init__(self, message: str = "Database operation failed") -> None:
        super().__init__(code="DATABASE_ERROR", message=message, status_code=500)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(code="UNAUTHORIZED", message=message, status_code=401)
