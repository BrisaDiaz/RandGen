"""Shared fixtures for application and endpoint tests."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app


class InMemorySampleRepository:
    """Test repository that keeps generated samples in process memory."""

    def __init__(self) -> None:
        self.samples: dict[str, list[int | float]] = {}
        self.available = True
        self.fail_save = False

    def save(
        self,
        request_id: str,
        numbers: Sequence[int | float],
        *,
        expiration_seconds: int,
    ) -> None:
        if self.fail_save:
            from redis.exceptions import ConnectionError

            raise ConnectionError("private connection detail")
        self.samples[request_id] = list(numbers)

    def get(self, request_id: str) -> list[int | float] | None:
        return self.samples.get(request_id)

    def ping(self) -> bool:
        if not self.available:
            from redis.exceptions import ConnectionError

            raise ConnectionError("private connection detail")
        return True


@pytest.fixture
def app() -> Iterator[Flask]:
    """Create one isolated test application with CSRF checks enabled."""
    application = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": True,
            "RATELIMIT_ENABLED": False,
            "SENTRY_DSN": None,
        }
    )
    repository = InMemorySampleRepository()
    application.extensions["generated_sample_repository"] = repository
    application.extensions["test_sample_repository"] = repository
    yield application


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    """Return a Flask test client."""
    return app.test_client()


def csrf_token(client: FlaskClient) -> str:
    """Read the CSRF token emitted by the home-page form."""
    response = client.get("/")
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match is not None
    return match.group(1).decode()
