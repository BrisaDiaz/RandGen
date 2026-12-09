"""Environment-specific application settings."""

from __future__ import annotations

import os
import secrets
from typing import Any


def _as_bool(value: str | None, *, default: bool = False) -> bool:
    """Parse a conventional environment boolean."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config(environment: str) -> dict[str, Any]:
    """Build Flask configuration for development, testing, or production."""
    is_production = environment == "production"
    secret_key = os.getenv("SECRET_KEY")
    if is_production and (
        not secret_key
        or secret_key == "change-me"
        or secret_key.startswith("replace-with-")
        or len(secret_key) < 32
    ):
        raise RuntimeError("SECRET_KEY must be configured with a strong production value.")

    redis_url = os.getenv("REDIS_URL")
    if is_production and not redis_url:
        raise RuntimeError("REDIS_URL must be configured in production.")
    if not redis_url:
        redis_url = "redis://localhost:6379/0"
    return {
        "APP_ENV": environment,
        "DEBUG": environment == "development",
        "TESTING": environment == "testing",
        "SECRET_KEY": secret_key
        or ("test-secret" if environment == "testing" else secrets.token_hex(32)),
        "REDIS_URL": redis_url,
        "RATELIMIT_STORAGE_URI": "memory://" if environment == "testing" else redis_url,
        "RATELIMIT_ENABLED": environment != "testing",
        "WTF_CSRF_ENABLED": environment != "testing",
        "MAX_CONTENT_LENGTH": 16 * 1024,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": is_production and _as_bool(os.getenv("HTTPS_ENABLED")),
        "PREFERRED_URL_SCHEME": "https" if is_production else "http",
        "TALISMAN_FORCE_HTTPS": is_production and _as_bool(os.getenv("HTTPS_ENABLED")),
        "TALISMAN_STRICT_TRANSPORT_SECURITY": (
            is_production and _as_bool(os.getenv("HTTPS_ENABLED"))
        ),
        "TRUST_PROXY_HEADERS": _as_bool(os.getenv("TRUST_PROXY_HEADERS"), default=is_production),
        "CONTENT_SECURITY_POLICY": {
            "default-src": ["'self'"],
            "script-src": [
                "'self'",
                "'unsafe-inline'",
                "'unsafe-eval'",
                "https://cdn.tailwindcss.com",
            ],
            "style-src": ["'self'", "'unsafe-inline'", "https://fonts.googleapis.com"],
            "font-src": ["'self'", "https://fonts.gstatic.com"],
            "img-src": ["'self'", "data:"],
            "object-src": ["'none'"],
            "base-uri": ["'self'"],
            "frame-ancestors": ["'none'"],
        },
        "SENTRY_DSN": os.getenv("SENTRY_DSN"),
        "SENTRY_TRACES_SAMPLE_RATE": float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0")),
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO" if is_production else "DEBUG"),
        "JSON_LOGS": is_production,
    }
