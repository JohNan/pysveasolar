"""Token storage and lifecycle helpers for Svea Solar authentication."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import jwt

_LOGGER = logging.getLogger(__name__)


class TokenManager(ABC):
    """Abstract base class managing Svea Solar JWT tokens and installation ID."""

    def __init__(
        self,
        access_token: str | None = None,
        refresh_token: str | None = None,
        id_token: str | None = None,
        device_id: str | None = None,
    ) -> None:
        """Initialize the token manager."""
        self._access_token: str | None = access_token or None
        self._refresh_token: str | None = refresh_token or None
        self._id_token: str | None = id_token or None
        self._device_id: str = device_id or str(uuid4())

    @property
    def access_token(self) -> str | None:
        """Return the current access token."""
        return self._access_token

    @property
    def refresh_token(self) -> str | None:
        """Return the current refresh token."""
        return self._refresh_token

    @property
    def id_token(self) -> str | None:
        """Return the current identity token."""
        return self._id_token

    @property
    def device_id(self) -> str:
        """Return the persistent installation UUIDv4 device identifier."""
        return self._device_id

    @property
    def user_id(self) -> str | None:
        """Extract `custom:user-id` from `id_token` if present and decodable."""
        claims = self._decode_unverified(self._id_token)
        value = claims.get("custom:user-id") if claims else None
        return str(value) if isinstance(value, str) and value else None

    @property
    def user_role(self) -> str | None:
        """Extract `custom:role` from `id_token` if present and decodable."""
        claims = self._decode_unverified(self._id_token)
        value = claims.get("custom:role") if claims else None
        return str(value) if isinstance(value, str) and value else None

    @abstractmethod
    def update(
        self,
        access_token: str | None,
        refresh_token: str | None,
        id_token: str | None = None,
    ) -> None:
        """Persist updated tokens."""
        self._access_token = access_token or None
        self._refresh_token = refresh_token or None
        if id_token is not None:
            self._id_token = id_token or None

    def ensure_credentials(self) -> bool:
        """Return True if both access and refresh tokens are present."""
        if not self._access_token:
            _LOGGER.debug("Access token is missing")
            return False
        if not self._refresh_token:
            _LOGGER.debug("Refresh token is missing")
            return False
        return True

    def is_token_valid(self, leeway_seconds: int = 300) -> bool:
        """Return True if the access token decodes and is not expiring soon."""
        if not self._access_token:
            return False
        claims = self._decode_unverified(self._access_token)
        if not claims:
            return False
        exp = claims.get("exp")
        if not isinstance(exp, (int, float)):
            return False
        try:
            expires_at = datetime.fromtimestamp(exp, tz=UTC)
        except (OSError, OverflowError, ValueError):
            return False
        seconds_remaining = (expires_at - datetime.now(UTC)).total_seconds()
        if seconds_remaining < leeway_seconds:
            _LOGGER.debug(
                "Access token expires in %.1f seconds (leeway %s s)",
                seconds_remaining,
                leeway_seconds,
            )
            return False
        return True

    @staticmethod
    def _decode_unverified(token: str | None) -> dict[str, Any] | None:
        if not token:
            return None
        try:
            decoded = jwt.decode(token, options={"verify_signature": False})
        except (jwt.PyJWTError, TypeError, ValueError) as err:
            _LOGGER.debug("Failed to decode JWT token: %s", err)
            return None
        return decoded if isinstance(decoded, dict) else None


class InMemoryTokenManager(TokenManager):
    """Simple in-memory TokenManager implementation."""

    def update(
        self,
        access_token: str | None,
        refresh_token: str | None,
        id_token: str | None = None,
    ) -> None:
        """Update tokens in memory."""
        super().update(access_token, refresh_token, id_token)
