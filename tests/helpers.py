"""Shared helpers for pysveasolar unit tests."""

from __future__ import annotations

import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import jwt
from aiohttp import web
from aiohttp.test_utils import BaseTestServer, TestServer

TEST_JWT_SECRET = "test-hmac-secret-key-at-least-32-bytes!"


def make_jwt(exp_offset: int = 3600, extra: dict[str, Any] | None = None) -> str:
    """Create a signed test JWT with an explicit exp offset."""
    payload: dict[str, Any] = {"exp": int(time.time()) + exp_offset}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@dataclass
class RecordedRequest:
    """Captured request sent to the local aiohttp test server."""

    method: str
    path_qs: str
    path: str
    headers: dict[str, str]
    body: Any


@dataclass
class QueuedResponse:
    """Queued response for the local aiohttp test server."""

    status: int = 200
    payload: Any = None
    body: str | None = None


@dataclass
class FakeSveaServer:
    """In-process aiohttp server returning queued responses by (method, path)."""

    server: BaseTestServer
    requests: list[RecordedRequest] = field(default_factory=list)
    _queues: dict[tuple[str, str], list[QueuedResponse]] = field(default_factory=dict)

    @property
    def base_url(self) -> str:
        """Return base API URL pointing at the ephemeral test server."""
        return str(self.server.make_url("/api"))

    def add(
        self,
        method: str,
        path: str,
        *,
        status: int = 200,
        payload: Any = None,
        body: str | None = None,
    ) -> None:
        """Enqueue a response for a given method and path under /api/."""
        key = (method.upper(), f"/api/{path.lstrip('/')}")
        self._queues.setdefault(key, []).append(
            QueuedResponse(status=status, payload=payload, body=body)
        )

    def count_requests(self, method: str, path: str) -> int:
        """Return how many requests matched the given method and /api/ path."""
        target = f"/api/{path.lstrip('/')}"
        return sum(
            1
            for req in self.requests
            if req.method == method.upper() and req.path == target
        )

    async def handle(self, request: web.Request) -> web.Response:
        """Dispatch incoming request to queued response."""
        raw = await request.text()
        parsed_body: Any = None
        if raw:
            try:
                parsed_body = json.loads(raw)
            except ValueError:
                parsed_body = raw

        self.requests.append(
            RecordedRequest(
                method=request.method,
                path_qs=request.path_qs,
                path=request.path,
                headers=dict(request.headers),
                body=parsed_body,
            )
        )

        key = (request.method.upper(), request.path)
        queue = self._queues.get(key)
        if not queue:
            return web.json_response(
                {"title": f"Unmocked {request.method} {request.path}"},
                status=404,
            )
        resp = queue.pop(0)
        if resp.body is not None:
            return web.Response(status=resp.status, text=resp.body)
        return web.json_response(resp.payload, status=resp.status)


async def run_with_fake_server(
    test_fn: Callable[[FakeSveaServer], Awaitable[None]],
) -> None:
    """Start an ephemeral FakeSveaServer, execute test_fn, and tear down."""
    holder: dict[str, FakeSveaServer] = {}

    async def _handler(request: web.Request) -> web.Response:
        return await holder["fake"].handle(request)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", _handler)
    async with TestServer(app) as server:
        fake = FakeSveaServer(server=server)
        holder["fake"] = fake
        await test_fn(fake)
