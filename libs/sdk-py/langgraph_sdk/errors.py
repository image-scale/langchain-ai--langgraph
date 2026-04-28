"""SDK errors."""

from __future__ import annotations

from typing import Optional

import httpx


class APIStatusError(Exception):
    """Base class for API status errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 0,
        response: Optional[httpx.Response] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class BadRequestError(APIStatusError):
    """400 Bad Request error."""

    def __init__(self, message: str = "Bad Request", **kwargs) -> None:
        kwargs.setdefault("status_code", 400)
        super().__init__(message, **kwargs)


class AuthenticationError(APIStatusError):
    """401 Authentication error."""

    def __init__(self, message: str = "Authentication failed", **kwargs) -> None:
        kwargs.setdefault("status_code", 401)
        super().__init__(message, **kwargs)


class PermissionDeniedError(APIStatusError):
    """403 Permission denied error."""

    def __init__(self, message: str = "Permission denied", **kwargs) -> None:
        kwargs.setdefault("status_code", 403)
        super().__init__(message, **kwargs)


class NotFoundError(APIStatusError):
    """404 Not found error."""

    def __init__(self, message: str = "Not found", **kwargs) -> None:
        kwargs.setdefault("status_code", 404)
        super().__init__(message, **kwargs)


class ConflictError(APIStatusError):
    """409 Conflict error."""

    def __init__(self, message: str = "Conflict", **kwargs) -> None:
        kwargs.setdefault("status_code", 409)
        super().__init__(message, **kwargs)


class UnprocessableEntityError(APIStatusError):
    """422 Unprocessable entity error."""

    def __init__(self, message: str = "Unprocessable entity", **kwargs) -> None:
        kwargs.setdefault("status_code", 422)
        super().__init__(message, **kwargs)


class RateLimitError(APIStatusError):
    """429 Rate limit error."""

    def __init__(self, message: str = "Rate limit exceeded", **kwargs) -> None:
        kwargs.setdefault("status_code", 429)
        super().__init__(message, **kwargs)


class InternalServerError(APIStatusError):
    """500 Internal server error."""

    def __init__(self, message: str = "Internal server error", **kwargs) -> None:
        kwargs.setdefault("status_code", 500)
        super().__init__(message, **kwargs)


def _raise_for_status_typed(response: httpx.Response) -> None:
    """Raise a typed error for HTTP status codes."""
    status_code = response.status_code

    if status_code < 400:
        return

    message = response.text or f"HTTP {status_code}"

    error_classes = {
        400: BadRequestError,
        401: AuthenticationError,
        403: PermissionDeniedError,
        404: NotFoundError,
        409: ConflictError,
        422: UnprocessableEntityError,
        429: RateLimitError,
    }

    error_class = error_classes.get(status_code, InternalServerError)
    raise error_class(message, status_code=status_code, response=response)
