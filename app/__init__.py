"""Flask application factory."""

from __future__ import annotations

import os
import uuid
from collections.abc import Mapping
from typing import Any

import redis
import sentry_sdk
from flask import Flask, Response, g
from sentry_sdk.integrations.flask import FlaskIntegration
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import load_config
from app.errors import register_error_handlers
from app.extensions import csrf, limiter, metrics, talisman
from app.logging_config import configure_logging
from app.repositories.generated_samples import RedisGeneratedSampleRepository


def create_app(config_override: Mapping[str, Any] | None = None) -> Flask:
    """Create and configure a RandGen Flask application instance."""
    from dotenv import load_dotenv

    load_dotenv()
    environment = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "development")).lower()
    if environment not in {"development", "testing", "production"}:
        raise ValueError(f"Unsupported APP_ENV: {environment}")

    app = Flask(__name__)
    app.config.from_mapping(load_config(environment))
    if config_override:
        app.config.update(config_override)

    configure_logging(app.config["LOG_LEVEL"], json_logs=app.config["JSON_LOGS"])
    if app.config["TRUST_PROXY_HEADERS"]:
        app.wsgi_app = ProxyFix(  # type: ignore[method-assign]
            app.wsgi_app, x_for=1, x_proto=1, x_host=1
        )

    @app.before_request
    def assign_request_id() -> None:
        g.request_id = str(uuid.uuid4())

    @app.after_request
    def add_request_id_header(response: Response) -> Response:
        request_id = getattr(g, "request_id", None) or str(uuid.uuid4())
        g.request_id = request_id
        response.headers["X-Request-ID"] = request_id
        return response

    redis_client = redis.Redis.from_url(
        app.config["REDIS_URL"],
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=2,
    )
    app.extensions["generated_sample_repository"] = RedisGeneratedSampleRepository(redis_client)

    csrf.init_app(app)
    limiter.init_app(app)
    talisman.init_app(
        app,
        content_security_policy=app.config["CONTENT_SECURITY_POLICY"],
        force_https=app.config["TALISMAN_FORCE_HTTPS"],
        strict_transport_security=app.config["TALISMAN_STRICT_TRANSPORT_SECURITY"],
        session_cookie_secure=app.config["SESSION_COOKIE_SECURE"],
    )
    metrics.init_app(app)

    from app.blueprints.health import bp as health_blueprint
    from app.routes import bp as main_blueprint

    app.register_blueprint(main_blueprint)
    app.register_blueprint(health_blueprint)
    register_error_handlers(app)

    if app.config.get("SENTRY_DSN"):
        sentry_sdk.init(
            dsn=app.config["SENTRY_DSN"],
            integrations=[FlaskIntegration()],
            traces_sample_rate=app.config["SENTRY_TRACES_SAMPLE_RATE"],
            send_default_pii=False,
        )

    return app
