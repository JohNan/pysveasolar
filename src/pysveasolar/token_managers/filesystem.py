"""Filesystem-backed token manager for CLI and standalone scripts."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from pysveasolar.token_manager import TokenManager


class TokenManagerFileSystem(TokenManager):
    """TokenManager storing tokens and device_id in a JSON file."""

    def __init__(self, storage_file: Path | None = None) -> None:
        """Initialize the filesystem token manager."""
        self._storage_file = (
            storage_file
            if storage_file is not None
            else Path.home() / ".cache" / "pysveasolar" / "credentials"
        )
        self._storage_file.parent.mkdir(parents=True, exist_ok=True)
        super().__init__(device_id=str(uuid4()))

    def update(
        self,
        access_token: str | None,
        refresh_token: str | None,
        id_token: str | None = None,
    ) -> None:
        """Update tokens in memory and persist them to disk."""
        super().update(access_token, refresh_token, id_token)
        self.save()

    def save(self) -> None:
        """Write current tokens and device_id to the storage file."""
        payload = {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "id_token": self.id_token,
            "device_id": self.device_id,
        }
        with self._storage_file.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle)

    def load(self) -> None:
        """Load tokens and device_id from the storage file."""
        with self._storage_file.open(encoding="utf-8") as handle:
            credentials = json.load(handle)
        stored_device_id = credentials.get("device_id")
        if isinstance(stored_device_id, str) and stored_device_id:
            self._device_id = stored_device_id
        self._access_token = credentials.get("access_token") or None
        self._refresh_token = credentials.get("refresh_token") or None
        self._id_token = credentials.get("id_token") or None
