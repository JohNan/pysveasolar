"""Tests for Auth transport, headers, locking, retry, and error mapping."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp
import pytest
from helpers import FakeSveaServer, make_jwt, run_with_fake_server

from pysveasolar.auth import Auth, ClientConfig
from pysveasolar.errors import (
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    ServerError,
    SveaSolarApiError,
)
from pysveasolar.token_manager import InMemoryTokenManager


async def test_headers_include_required_metadata_and_exclude_connection_on_ws() -> None:
    tm = InMemoryTokenManager(
        make_jwt(),
        "ref_1",
        make_jwt(extra={"custom:user-id": "usr_1"}),
        device_id="dev-uuid",
    )
    config = ClientConfig(
        timezone="Europe/Stockholm",
        locale="en-GB",
        target_user_id="usr_target",
        mocked=False,
    )
    async with aiohttp.ClientSession() as session:
        auth = Auth(session, tm, config)
        rest_headers = auth.build_headers()
        assert rest_headers["Authorization"].startswith("Bearer ")
        assert rest_headers["X-Id-Token"] == tm.id_token
        assert rest_headers["Connection"] == "close"
        assert rest_headers["X-Timezone"] == "Europe/Stockholm"
        assert rest_headers["X-Locale"] == "en-GB"
        assert rest_headers["X-App-Version"] == "2.1.2-110126"
        assert rest_headers["X-Platform"] == "Android"
        assert rest_headers["X-Model"] == "Google Pixel 8"
        assert rest_headers["X-Bundle"] == "com.sveasolar"
        assert rest_headers["X-Device-Id"] == "dev-uuid"
        assert rest_headers["X-Target-User-Id"] == "usr_target"
        assert rest_headers["X-Mocked"] == "false"

        ws_headers = auth.build_headers(is_websocket=True)
        assert "Connection" not in ws_headers
        assert ws_headers["Authorization"].startswith("Bearer ")


async def test_request_401_refreshes_and_retries_once() -> None:
    old_access = make_jwt(3600, {"jti": "old"})
    new_access = make_jwt(3600, {"jti": "new"})
    tm = InMemoryTokenManager(old_access, "ref_1", "id_1", device_id="dev-1")

    async def _run(fake: FakeSveaServer) -> None:
        fake.add("GET", "v1/user", status=401, payload={"title": "Unauthorized"})
        fake.add(
            "POST",
            "v2/auth/refresh",
            status=200,
            payload={
                "accessToken": new_access,
                "refreshToken": "ref_2",
                "idToken": "id_2",
            },
        )
        fake.add("GET", "v1/user", status=200, payload={"id": "usr_1"})

        async with aiohttp.ClientSession() as session:
            auth = Auth(session, tm, ClientConfig(base_url=fake.base_url))
            result = await auth.async_request("GET", "v1/user")

        assert result == {"id": "usr_1"}
        assert tm.access_token == new_access
        assert tm.refresh_token == "ref_2"
        assert tm.id_token == "id_2"
        refresh_req = next(r for r in fake.requests if r.path == "/api/v2/auth/refresh")
        assert "Authorization" not in refresh_req.headers
        assert refresh_req.body == {"refreshToken": "ref_1"}

    await run_with_fake_server(_run)


async def test_concurrent_401_refreshes_only_once() -> None:
    old_access = make_jwt(3600, {"jti": "old"})
    new_access = make_jwt(3600, {"jti": "new"})
    tm = InMemoryTokenManager(old_access, "ref_1", "id_1", device_id="dev-1")

    async def _run(fake: FakeSveaServer) -> None:
        fake.add("GET", "v2/home", status=401, payload={"title": "Unauthorized"})
        fake.add("GET", "v1/user", status=401, payload={"title": "Unauthorized"})
        fake.add(
            "POST",
            "v2/auth/refresh",
            status=200,
            payload={
                "accessToken": new_access,
                "refreshToken": "ref_2",
                "idToken": "id_2",
            },
        )
        fake.add("GET", "v2/home", status=200, payload=[])
        fake.add("GET", "v1/user", status=200, payload={"id": "usr_1"})

        async with aiohttp.ClientSession() as session:
            auth = Auth(session, tm, ClientConfig(base_url=fake.base_url))
            res1, res2 = await asyncio.gather(
                auth.async_request("GET", "v2/home"),
                auth.async_request("GET", "v1/user"),
            )

        assert res1 == []
        assert res2 == {"id": "usr_1"}
        assert fake.count_requests("POST", "v2/auth/refresh") == 1

    await run_with_fake_server(_run)


async def test_auth_endpoint_401_does_not_refresh() -> None:
    tm = InMemoryTokenManager(make_jwt(), "ref_1")

    async def _run(fake: FakeSveaServer) -> None:
        fake.add(
            "POST",
            "v2/auth/login",
            status=401,
            payload={
                "title": "Unauthorized",
                "errorCode": "user_not_authorized",
                "errors": [],
            },
        )
        async with aiohttp.ClientSession() as session:
            auth = Auth(session, tm, ClientConfig(base_url=fake.base_url))
            with pytest.raises(AuthenticationError) as exc_info:
                await auth.async_request(
                    "POST",
                    "v2/auth/login",
                    json={"email": "a@b.se", "password": "bad"},
                    include_auth=False,
                    include_id_token=False,
                )

        assert exc_info.value.status == 401
        assert exc_info.value.error_code == "user_not_authorized"
        assert fake.count_requests("POST", "v2/auth/refresh") == 0

    await run_with_fake_server(_run)


async def test_error_envelope_subclass_mapping() -> None:
    tm = InMemoryTokenManager(make_jwt(), "ref_1")
    cases: list[tuple[str, int, dict[str, Any], type[SveaSolarApiError]]] = [
        (
            "v2/economy",
            400,
            {
                "title": "Bad request",
                "errorCode": "no_economy_assets_found",
                "errors": ["missing"],
            },
            BadRequestError,
        ),
        (
            "v1/peak-fee/loc_1",
            404,
            {
                "title": "Not found",
                "errorCode": "peak_tariff_not_found",
                "errors": [],
            },
            NotFoundError,
        ),
        (
            "v2/home",
            500,
            {"title": "Internal server error", "errorCode": None, "errors": []},
            ServerError,
        ),
    ]

    async def _run(fake: FakeSveaServer) -> None:
        for path, status, payload, _ in cases:
            fake.add("GET", path, status=status, payload=payload)

        async with aiohttp.ClientSession() as session:
            auth = Auth(session, tm, ClientConfig(base_url=fake.base_url))
            for path, status, payload, exc_cls in cases:
                with pytest.raises(exc_cls) as exc_info:
                    await auth.async_request("GET", path)
                assert exc_info.value.status == status
                assert exc_info.value.error_code == payload["errorCode"]

    await run_with_fake_server(_run)
