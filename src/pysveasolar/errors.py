"""Exception hierarchy for pysveasolar."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class SveaSolarError(Exception):
    """Base error for all Svea Solar client errors."""


class SveaSolarApiError(SveaSolarError):
    """Error returned by the Svea Solar REST API."""

    def __init__(
        self,
        status: int,
        title: str | None = None,
        error_code: str | None = None,
        errors: tuple[str, ...] = (),
        message: str | None = None,
    ) -> None:
        """Initialize API error details."""
        self.status = status
        self.title = title
        self.error_code = error_code
        self.errors = errors
        if message is None:
            parts = [f"HTTP {status}"]
            if title:
                parts.append(title)
            if error_code:
                parts.append(f"[{error_code}]")
            if errors:
                parts.append("; ".join(errors))
            message = ": ".join(parts)
        super().__init__(message)

    @classmethod
    def from_response(cls, status: int, payload: Any) -> SveaSolarApiError:
        """Instantiate the appropriate subclass from an HTTP status and body."""
        title: str | None = None
        error_code: str | None = None
        errors: tuple[str, ...] = ()

        if isinstance(payload, Mapping):
            raw_title = payload.get("title")
            title = str(raw_title) if raw_title is not None else None
            raw_code = payload.get("errorCode")
            error_code = str(raw_code) if raw_code is not None else None
            raw_errors = payload.get("errors")
            if isinstance(raw_errors, list):
                errors = tuple(str(item) for item in raw_errors)
        elif isinstance(payload, str) and payload.strip():
            title = payload.strip()

        error_cls: type[SveaSolarApiError]
        if status == 401:
            error_cls = AuthenticationError
        elif status == 400:
            error_cls = BadRequestError
        elif status == 404:
            error_cls = NotFoundError
        elif status >= 500:
            error_cls = ServerError
        else:
            error_cls = SveaSolarApiError

        return error_cls(
            status=status,
            title=title,
            error_code=error_code,
            errors=errors,
        )


HttpError = SveaSolarApiError


class AuthenticationError(SveaSolarApiError):
    """Error raised when authentication or token refresh fails (HTTP 401)."""


class BadRequestError(SveaSolarApiError):
    """Error raised on HTTP 400 Bad Request."""


class NotFoundError(SveaSolarApiError):
    """Error raised on HTTP 404 Not Found."""


class ServerError(SveaSolarApiError):
    """Error raised on HTTP 5xx Server Error."""


class WebsocketError(SveaSolarError):
    """Base error for WebSocket failures."""


class ConnectionClosedError(WebsocketError):
    """Error raised when the WebSocket closes unexpectedly."""


class ConnectionFailedError(WebsocketError):
    """Error raised when the WebSocket encounters a transport failure."""


class CannotConnectError(WebsocketError):
    """Error raised when connecting to the WebSocket fails."""


class InvalidMessageError(WebsocketError):
    """Error raised when an unexpected or non-text WebSocket message arrives."""


class WebsocketTimeoutError(WebsocketError):
    """Error raised when the WebSocket receive timeout elapses."""
