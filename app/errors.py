"""Consistent HTTP and unexpected-error responses."""

from flask import Flask, Response, current_app, g, jsonify
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException


def register_error_handlers(app: Flask) -> None:
    """Register JSON error handlers without exposing internal exception details."""

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> Response:
        response = jsonify(
            error={
                "code": error.name.lower().replace(" ", "_"),
                "message": error.name,
            },
            request_id=getattr(g, "request_id", None),
        )
        response.status_code = error.code or 500
        return response

    @app.errorhandler(CSRFError)
    def handle_csrf_error(_error: CSRFError) -> Response:
        response = jsonify(
            error={
                "code": "csrf_error",
                "message": "The request could not be validated. Reload the page.",
            },
            request_id=getattr(g, "request_id", None),
        )
        response.status_code = 400
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception) -> tuple[Response, int]:
        current_app.logger.exception("Unhandled application error", exc_info=error)
        return (
            jsonify(
                error={
                    "code": "internal_server_error",
                    "message": "An unexpected error occurred.",
                },
                request_id=getattr(g, "request_id", None),
            ),
            500,
        )
