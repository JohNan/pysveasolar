"""HTTP and WebSocket authentication layer for Svea Solar."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from aiohttp import ClientSession, ClientWebSocketResponse, WSServerHandshakeError

from pysveasolar.errors import AuthenticationError, SveaSolarApiError
from pysveasolar.token_manager import TokenManager

_LOGGER = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://prod.app.sveasolar.com/api"
DEFAULT_WS_BASE_URL = "wss://prod.app.sveasolar.com/api"
DEFAULT_TIMEZONE = "Europe/Stockholm"
DEFAULT_LOCALE = "sv-SE"
DEFAULT_APP_VERSION = "2.1.2-110126"
DEFAULT_PLATFORM = "Android"
DEFAULT_MODEL = "Google Pixel 8"
DEFAULT_BUNDLE = "com.sveasolar"


@dataclass(frozen=True, slots=True)
class ClientConfig:
    """Configuration for Svea Solar client headers and endpoints."""

    base_url: str = DEFAULT_BASE_URL
    ws_base_url: str = DEFAULT_WS_BASE_URL
    timezone: str = DEFAULT_TIMEZONE
    locale: str = DEFAULT_LOCALE
    app_version: str = DEFAULT_APP_VERSION
    platform: str = DEFAULT_PLATFORM
    model: str = DEFAULT_MODEL
    bundle: str = DEFAULT_BUNDLE
    target_user_id: str | None = None
    mocked: bool | None = None


class Auth:
    """Authenticated HTTP and WebSocket transport with locked token refresh."""

    def __init__(
        self,
        session: ClientSession,
        token_manager: TokenManager,
        config: ClientConfig | None = None,
    ) -> None:
        """Initialize the auth helper."""
        self.session = session
        self.token_manager = token_manager
        self.config = config or ClientConfig()
        self._refresh_lock = asyncio.Lock()

    def build_headers(
        self,
        *,
        include_auth: bool = True,
        include_id_token: bool = True,
        is_websocket: bool = False,
        access_token: str | None = None,
        extra: Mapping[str, str] | None = None,
    ) -> dict[str, str]:
        """Build standard Svea Solar request or WebSocket handshake headers."""
        headers: dict[str, str] = {
            "X-Timezone": self.config.timezone,
            "X-App-Version": self.config.app_version,
            "X-Locale": self.config.locale,
            "X-Platform": self.config.platform,
            "X-Model": self.config.model,
            "X-Bundle": self.config.bundle,
            "X-Device-Id": self.token_manager.device_id,
        }
        if not is_websocket:
            headers["Connection"] = "close"
        if include_id_token and self.token_manager.id_token:
            headers["X-Id-Token"] = self.token_manager.id_token
        if include_auth:
            token = access_token or self.token_manager.access_token
            if token:
                headers["Authorization"] = f"Bearer {token}"
        if self.config.target_user_id:
            headers["X-Target-User-Id"] = self.config.target_user_id
        if self.config.mocked is not None:
            headers["X-Mocked"] = "true" if self.config.mocked else "false"
        if extra:
            headers.update(extra)
        return headers

    async def async_get_access_token(self) -> str:
        """Return a valid access token, refreshing when expired or near expiry."""
        if self.token_manager.is_token_valid() and self.token_manager.access_token:
            return self.token_manager.access_token
        return await self.async_refresh_access_token()

    async def async_refresh_access_token(
        self, *, failed_token: str | None = None
    ) -> str:
        """Refresh the access token using an asyncio lock to prevent races."""
        async with self._refresh_lock:
            current_token = self.token_manager.access_token
            if (
                failed_token is not None
                and current_token is not None
                and current_token != failed_token
                and self.token_manager.is_token_valid()
            ):
                return current_token

            refresh_token = self.token_manager.refresh_token
            if not refresh_token:
                raise AuthenticationError(
                    status=401,
                    title="Missing refresh token",
                    error_code="user_not_authorized",
                )

            _LOGGER.debug("Refreshing Svea Solar access token")
            url = f"{self.config.base_url.rstrip('/')}/v2/auth/refresh"
            headers = self.build_headers(
                include_auth=False,
                include_id_token=True,
                is_websocket=False,
                extra={"Content-Type": "application/json"},
            )
            async with self.session.request(
                "POST",
                url,
                headers=headers,
                json={"refreshToken": refresh_token},
            ) as response:
                payload = await self._parse_response_body(response)
                if response.status >= 400:
                    raise AuthenticationError(
                        status=response.status,
                        title=(
                            str(payload.get("title"))
                            if isinstance(payload, Mapping)
                            and payload.get("title") is not None
                            else "Token refresh failed"
                        ),
                        error_code=(
                            str(payload.get("errorCode"))
                            if isinstance(payload, Mapping)
                            and payload.get("errorCode") is not None
                            else "user_not_authorized"
                        ),
                    )

            if not isinstance(payload, Mapping) or not payload.get("accessToken"):
                raise AuthenticationError(
                    status=401,
                    title="Refresh response missing accessToken",
                    error_code="user_not_authorized",
                )

            new_access = str(payload["accessToken"])
            new_refresh = str(payload.get("refreshToken") or refresh_token)
            raw_id = payload.get("idToken")
            new_id = str(raw_id) if raw_id else self.token_manager.id_token
            self.token_manager.update(new_access, new_refresh, new_id)
            return new_access

    async def async_request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: Mapping[str, str] | None = None,
        include_auth: bool = True,
        include_id_token: bool = True,
    ) -> Any:
        """Perform an HTTP request with automatic 401 refresh-and-retry once."""
        clean_path = path.lstrip("/")
        is_auth_path = "/auth/" in f"/{clean_path}"
        url = f"{self.config.base_url.rstrip('/')}/{clean_path}"

        extra_headers: dict[str, str] | None = (
            {"Content-Type": "application/json"} if json is not None else None
        )

        token_used: str | None = None
        if include_auth:
            token_used = await self.async_get_access_token()

        for attempt in range(2):
            headers = self.build_headers(
                include_auth=include_auth,
                include_id_token=include_id_token,
                is_websocket=False,
                access_token=token_used,
                extra=extra_headers,
            )
            async with self.session.request(
                method,
                url,
                headers=headers,
                json=json,
                params=params,
            ) as response:
                if (
                    response.status == 401
                    and include_auth
                    and not is_auth_path
                    and attempt == 0
                ):
                    _LOGGER.debug(
                        "Received 401 for %s %s; refreshing token and retrying",
                        method,
                        clean_path,
                    )
                    token_used = await self.async_refresh_access_token(
                        failed_token=token_used
                    )
                    continue

                payload = await self._parse_response_body(response)
                if response.status >= 400:
                    raise SveaSolarApiError.from_response(response.status, payload)
                return payload

        raise AuthenticationError(
            status=401,
            title="Request unauthorized after token refresh",
            error_code="user_not_authorized",
        )

    async def async_connect_websocket(
        self,
        path: str,
        *,
        receive_timeout: float = 60.0,
    ) -> ClientWebSocketResponse:
        """Connect to a Svea Solar WebSocket stream with 401 handshake retry."""
        clean_path = path.lstrip("/")
        uri = f"{self.config.ws_base_url.rstrip('/')}/{clean_path}"
        token = await self.async_get_access_token()

        for attempt in range(2):
            headers = self.build_headers(
                include_auth=True,
                include_id_token=True,
                is_websocket=True,
                access_token=token,
            )
            try:
                websocket = await self.session.ws_connect(
                    uri,
                    headers=headers,
                    receive_timeout=receive_timeout,
                )
            except WSServerHandshakeError as err:
                if err.status == 401 and attempt == 0:
                    _LOGGER.debug(
                        "WebSocket handshake 401 for %s; refreshing token and retrying",
                        clean_path,
                    )
                    token = await self.async_refresh_access_token(failed_token=token)
                    continue
                if err.status == 401:
                    raise AuthenticationError(
                        status=401,
                        title="WebSocket unauthorized",
                        error_code="user_not_authorized",
                    ) from err
                raise
            _LOGGER.debug("Connected to WebSocket at %s", uri)
            return websocket

        raise AuthenticationError(
            status=401,
            title="WebSocket unauthorized after token refresh",
            error_code="user_not_authorized",
        )

    @staticmethod
    async def _parse_response_body(response: Any) -> Any:
        text = await response.text()
        if not text:
            return None
        content_type = response.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            try:
                return await response.json(content_type=None)
            except ValueError:
                return text
        try:
            import json

            return json.loads(text)
        except ValueError:
            return text
