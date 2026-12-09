"""Tests for production log formatting."""

import json
import logging

from flask import Flask, g

from app.logging_config import JsonFormatter


def test_json_formatter_includes_correlation_id(app: Flask) -> None:
    record = logging.LogRecord(
        name="randgen",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="request complete",
        args=(),
        exc_info=None,
    )
    with app.test_request_context("/"):
        g.request_id = "request-123"

        payload = json.loads(JsonFormatter().format(record))

    assert payload["message"] == "request complete"
    assert payload["request_id"] == "request-123"
    assert payload["level"] == "INFO"
