"""Tests for WebSocket streaming, keepalive, timeout, and 401 refresh."""

from __future__ import annotations

import json
import time
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import jwt
import pytest
from aiohttp import WSMsgType, WSServerHandshakeError

from pysveasolar import (
    HomeBadge,
    Households,
    LocationPowerFlow,
    SveaSolarAPI,
    VehicleDetails,
    WebsocketTimeoutError,
)
from pysveasolar.token_manager import InMemoryTokenManager


def _make_jwt() -> str:
    return jwt.encode(
        {"exp": int(time.time()) + 3600},
        "test-hmac-secret-key-at-least-32-bytes!",
        algorithm="HS256",
    )


class _FakeWSMessage:
    def __init__(self, msg_type: WSMsgType, payload: dict[str, Any] | None = None):
        self.type = msg_type
        self._payload = payload or {}
        self.data = json.dumps(self._payload)

    def json(self) -> dict[str, Any]:
        return self._payload


class _FakeWebSocket:
    def __init__(self, events: list[_FakeWSMessage | Exception]) -> None:
        self._events = list(events)
        self.closed = False

    async def receive(self) -> _FakeWSMessage:
        if not self._events:
            raise TimeoutError()
        item = self._events.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def exception(self) -> Exception | None:
        return None

    async def close(self) -> None:
        self.closed = True


async def test_listen_home_badges_keepalive_and_timeout() -> None:
    tm = InMemoryTokenManager(_make_jwt(), "ref_1")
    fake_ws = _FakeWebSocket(
        [
            _FakeWSMessage(
                WSMsgType.TEXT,
                {
                    "id": "evt_1",
                    "type": "KeepAlive",
                    "data": {},
                    "time": "2026-12-26T23:50:00Z",
                    "dataContentType": "application/json",
                    "source": "svea-api",
                },
            ),
            _FakeWSMessage(
                WSMsgType.TEXT,
                {
                    "id": "evt_2",
                    "type": "BadgesUpdated",
                    "data": [
                        {
                            "id": "bat_01",
                            "title": "Homevolt",
                            "type": "Battery",
                            "fill": 0.68,
                            "props": {"status": "Discharging"},
                        }
                    ],
                    "time": "2026-12-26T23:50:15Z",
                    "dataContentType": "application/json",
                    "source": "home-service",
                },
            ),
        ]
    )
    received: list[list[HomeBadge]] = []
    keep_alives = 0
    connected = False

    def _on_connected() -> None:
        nonlocal connected
        connected = True

    def _on_keep_alive(_msg: Any) -> None:
        nonlocal keep_alives
        keep_alives += 1

    async with aiohttp.ClientSession() as session:
        api = SveaSolarAPI(session, tm)
        with (
            patch.object(
                api.auth, "async_connect_websocket", new=AsyncMock(return_value=fake_ws)
            ),
            pytest.raises(WebsocketTimeoutError),
        ):
            await api.async_listen_home_badges(
                data_callback=lambda msg: received.append(msg.data),
                connected_callback=_on_connected,
                keep_alive_callback=_on_keep_alive,
            )

    assert connected is True
    assert keep_alives == 1
    assert len(received) == 1
    assert received[0][0].fill == 0.68
    assert received[0][0].status == "Discharging"
    assert fake_ws.closed is True


async def test_listen_power_flow_ev_and_shared_assets() -> None:
    tm = InMemoryTokenManager(_make_jwt(), "ref_1")
    flows: list[LocationPowerFlow] = []
    evs: list[VehicleDetails] = []
    households: list[Households] = []

    async with aiohttp.ClientSession() as session:
        api = SveaSolarAPI(session, tm)

        ws_flow = _FakeWebSocket(
            [
                _FakeWSMessage(
                    WSMsgType.TEXT,
                    {
                        "id": "e1",
                        "type": "LiveData",
                        "data": {
                            "id": "loc_1",
                            "name": "Home",
                            "powerFlow": {"sources": [], "destinations": []},
                        },
                        "time": "2026-12-26T23:50:20Z",
                        "dataContentType": "application/json",
                        "source": "live-data-service",
                    },
                )
            ]
        )
        with (
            patch.object(
                api.auth, "async_connect_websocket", new=AsyncMock(return_value=ws_flow)
            ),
            pytest.raises(WebsocketTimeoutError),
        ):
            await api.async_listen_live_power_flow(lambda m: flows.append(m.data))

        ws_ev = _FakeWebSocket(
            [
                _FakeWSMessage(
                    WSMsgType.TEXT,
                    {
                        "id": "e2",
                        "type": "VehicleDetailsUpdated",
                        "data": {
                            "id": "veh_1",
                            "name": "Polestar 2",
                            "vehicleStatus": {
                                "batteryLevel": 65.0,
                                "chargingStatus": "SmartCharging",
                            },
                        },
                        "time": "2026-12-26T23:50:45Z",
                        "dataContentType": "application/json",
                        "source": "ev-service",
                    },
                )
            ]
        )
        with (
            patch.object(
                api.auth, "async_connect_websocket", new=AsyncMock(return_value=ws_ev)
            ),
            pytest.raises(WebsocketTimeoutError),
        ):
            await api.async_listen_ev_details("veh_1", lambda m: evs.append(m.data))

        ws_shared = _FakeWebSocket(
            [
                _FakeWSMessage(
                    WSMsgType.TEXT,
                    {
                        "id": "e3",
                        "type": "SharedAssetsUpdated",
                        "data": {
                            "myHousehold": {
                                "relations": [
                                    {
                                        "userId": "u1",
                                        "userName": "Erik",
                                        "sharedAssetCount": 2,
                                    }
                                ],
                                "invitations": [],
                            },
                            "sharedWithMe": {"relations": [], "invitations": []},
                        },
                        "time": "2026-12-26T23:50:30Z",
                        "dataContentType": "application/json",
                        "source": "household-sharing-service",
                    },
                )
            ]
        )
        with (
            patch.object(
                api.auth,
                "async_connect_websocket",
                new=AsyncMock(return_value=ws_shared),
            ),
            pytest.raises(WebsocketTimeoutError),
        ):
            await api.async_listen_shared_assets(lambda m: households.append(m.data))

    assert flows[0].id == "loc_1"
    assert evs[0].vehicle_status.battery_level == 65.0
    assert households[0].my_household.relations[0].shared_asset_count == 2


async def test_ws_handshake_401_refreshes_and_retries() -> None:
    tm = InMemoryTokenManager(_make_jwt(), "ref_1")
    fake_ws = _FakeWebSocket([])
    req_info = MagicMock()
    err_401 = WSServerHandshakeError(
        request_info=req_info, history=(), status=401, message="Unauthorized"
    )

    async with aiohttp.ClientSession() as session:
        api = SveaSolarAPI(session, tm)
        ws_connect_mock = AsyncMock(side_effect=[err_401, fake_ws])
        refresh_mock = AsyncMock(return_value=_make_jwt())
        with (
            patch.object(session, "ws_connect", new=ws_connect_mock),
            patch.object(api.auth, "async_refresh_access_token", new=refresh_mock),
        ):
            ws = await api.auth.async_connect_websocket("v2/home/ws")

    assert ws is fake_ws
    assert ws_connect_mock.await_count == 2
    assert refresh_mock.await_count == 1
