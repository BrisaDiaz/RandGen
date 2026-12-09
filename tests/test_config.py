"""Tests for production configuration safety."""

from __future__ import annotations

import pytest

from app.config import load_config


def test_production_requires_configured_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_KEY", "change-me")

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        load_config("production")


def test_production_requires_redis_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_KEY", "a" * 48)
    monkeypatch.delenv("REDIS_URL", raising=False)

    with pytest.raises(RuntimeError, match="REDIS_URL"):
        load_config("production")


def test_production_marks_cookie_secure_when_https_is_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SECRET_KEY", "a" * 48)
    monkeypatch.setenv("HTTPS_ENABLED", "true")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")

    config = load_config("production")

    assert config["SESSION_COOKIE_SECURE"] is True
    assert config["TALISMAN_FORCE_HTTPS"] is True
