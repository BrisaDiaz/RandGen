"""Redis-backed temporary persistence for generated samples."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Protocol

from redis import Redis

Number = int | float


class GeneratedSampleRepository(Protocol):
    """Persistence contract for temporary generated samples."""

    def save(
        self,
        request_id: str,
        numbers: Sequence[Number],
        *,
        expiration_seconds: int,
    ) -> None:
        """Store a sample until its expiration time."""
        ...

    def get(self, request_id: str) -> list[Number] | None:
        """Return a stored sample, or ``None`` if it expired or is missing."""
        ...

    def ping(self) -> bool:
        """Check whether the backing store is available."""
        ...


class RedisGeneratedSampleRepository:
    """Redis implementation of the generated-sample persistence contract."""

    def __init__(self, client: Redis) -> None:
        self._client = client

    @staticmethod
    def _key(request_id: str) -> str:
        return f"numbers:{request_id}"

    def save(
        self,
        request_id: str,
        numbers: Sequence[Number],
        *,
        expiration_seconds: int,
    ) -> None:
        self._client.set(
            self._key(request_id),
            json.dumps(numbers),
            ex=expiration_seconds,
        )

    def get(self, request_id: str) -> list[Number] | None:
        raw_data = self._client.get(self._key(request_id))
        if raw_data is None:
            return None
        return json.loads(raw_data)

    def ping(self) -> bool:
        return bool(self._client.ping())
