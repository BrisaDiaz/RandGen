"""Liveness and readiness endpoints."""

from flask import Blueprint, Response, current_app, jsonify
from redis.exceptions import RedisError

from app.repositories.generated_samples import GeneratedSampleRepository

bp = Blueprint("health", __name__)


def _repository() -> GeneratedSampleRepository:
    """Return the sample repository registered by the application factory."""
    return current_app.extensions["generated_sample_repository"]


@bp.get("/live")
def live() -> Response | tuple[Response, int]:
    """Report that the web process is running without checking dependencies."""
    return jsonify(status="alive"), 200


@bp.get("/health")
def health() -> Response | tuple[Response, int]:
    """Retain the legacy health URL while avoiding dependency error details."""
    try:
        _repository().ping()
    except RedisError as exc:
        current_app.logger.error("Health check could not reach Redis (%s)", type(exc).__name__)
        return jsonify(status="unhealthy", reason="Redis unavailable"), 503
    return jsonify(status="healthy", redis="connected"), 200


@bp.get("/ready")
def ready() -> Response | tuple[Response, int]:
    """Report readiness only when the temporary-sample store is reachable."""
    try:
        _repository().ping()
    except RedisError as exc:
        current_app.logger.error("Readiness check could not reach Redis (%s)", type(exc).__name__)
        return jsonify(status="not_ready"), 503
    return jsonify(status="ready"), 200
