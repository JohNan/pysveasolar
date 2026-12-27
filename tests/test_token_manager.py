"""Tests for TokenManager implementations."""

from __future__ import annotations

import time
from pathlib import Path

import jwt

from pysveasolar.token_manager import InMemoryTokenManager
from pysveasolar.token_managers.filesystem import TokenManagerFileSystem


def _make_jwt(payload: dict[str, object]) -> str:
    return jwt.encode(
        payload, "test-hmac-secret-key-at-least-32-bytes!", algorithm="HS256"
    )


def test_in_memory_token_manager_claims_and_expiry() -> None:
    future_exp = int(time.time()) + 3600
    access = _make_jwt({"exp": future_exp})
    id_tok = _make_jwt({"custom:user-id": "usr_01J9X", "custom:role": "user"})
    tm = InMemoryTokenManager(access, "ref_1", id_tok, device_id="dev-123")

    assert tm.access_token == access
    assert tm.refresh_token == "ref_1"
    assert tm.id_token == id_tok
    assert tm.device_id == "dev-123"
    assert tm.user_id == "usr_01J9X"
    assert tm.user_role == "user"
    assert tm.ensure_credentials() is True
    assert tm.is_token_valid() is True


def test_token_manager_expiry_and_malformed_tokens() -> None:
    soon_exp = int(time.time()) + 60
    tm = InMemoryTokenManager(_make_jwt({"exp": soon_exp}), "ref_1")
    assert tm.is_token_valid(leeway_seconds=300) is False
    assert tm.is_token_valid(leeway_seconds=10) is True

    expired = _make_jwt({"exp": int(time.time()) - 10})
    tm.update(expired, "ref_2", "not-a-jwt")
    assert tm.is_token_valid() is False
    assert tm.user_id is None
    assert tm.user_role is None

    tm.update("invalid-jwt", "ref_2")
    assert tm.is_token_valid() is False

    tm.update("", "")
    assert tm.ensure_credentials() is False
    assert tm.is_token_valid() is False


def test_token_manager_generates_device_id() -> None:
    tm1 = InMemoryTokenManager()
    tm2 = InMemoryTokenManager()
    assert tm1.device_id
    assert tm1.device_id != tm2.device_id


def test_token_manager_filesystem_round_trip(tmp_path: Path) -> None:
    creds_file = tmp_path / "nested" / "credentials.json"
    writer = TokenManagerFileSystem(creds_file)
    original_device_id = writer.device_id
    writer.update("acc_1", "ref_1", "id_1")

    reader = TokenManagerFileSystem(creds_file)
    reader.load()
    assert reader.access_token == "acc_1"
    assert reader.refresh_token == "ref_1"
    assert reader.id_token == "id_1"
    assert reader.device_id == original_device_id
