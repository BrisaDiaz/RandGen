"""Endpoint tests for generation, downloads, health, and errors."""

from __future__ import annotations

import re
from typing import NoReturn

import pytest
from flask import Flask
from flask.testing import FlaskClient

from tests.conftest import csrf_token

SAMPLE_RESULT = {
    "numbers": [1.239, 2.5, 3],
    "is_discrete_sample": False,
    "null_hypothesis": "sample of test",
    "chi_square_table": [],
    "chi_square_metadata": {
        "sample_size": 3,
        "significance_level": 0.05,
        "degrees_of_freedom": 2,
        "rejects_null_hypothesis": False,
        "chi_square_statistic": 1.0,
        "critical_chi_square": 5.991,
    },
    "ks_metadata": {},
    "ks_table": [],
    "intervals": [],
    "observed_frequencies": [],
    "expected_frequencies": [],
}


def test_home_page_has_csrf_token_and_request_id(client: FlaskClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert b'name="csrf_token"' in response.data
    assert response.headers["X-Request-ID"]


def test_post_without_csrf_token_is_rejected(client: FlaskClient) -> None:
    response = client.post("/generate", data={"distribution_type": "normal"})

    assert response.status_code == 400
    payload = response.json
    assert payload is not None
    assert payload["error"]["code"] == "csrf_error"
    assert response.headers["X-Request-ID"]


def test_generation_saves_sample_and_renders_result(
    client: FlaskClient, app: Flask, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "app.routes.generate_random_variables_with_tests",
        lambda arguments: SAMPLE_RESULT,
    )
    response = client.post(
        "/generate",
        data={
            "csrf_token": csrf_token(client),
            "distribution_type": "uniform",
            "significance_level": "0.05",
            "sample_size": "3",
            "a": "0",
            "b": "4",
            "decimal_places": "2",
        },
    )

    assert response.status_code == 200
    assert b"sample of test" in response.data
    request_id = re.search(rb'name="request_id" value="([^"]+)"', response.data)
    assert request_id is not None
    repository = app.extensions["test_sample_repository"]
    assert repository.samples[request_id.group(1).decode()] == SAMPLE_RESULT["numbers"]


def test_invalid_generation_form_redirects_to_home(client: FlaskClient) -> None:
    response = client.post(
        "/generate",
        data={
            "csrf_token": csrf_token(client),
            "distribution_type": "uniform",
            "significance_level": "0.05",
            "sample_size": "0",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "sample_size" in response.get_data(as_text=True).lower()


def test_download_returns_csv_for_saved_sample(client: FlaskClient, app: Flask) -> None:
    request_id = "d37977e8-724f-4d81-8f5a-b39187e667a1"
    repository = app.extensions["test_sample_repository"]
    repository.samples[request_id] = [1, 2.5]

    response = client.post(
        "/download/csv",
        data={"csrf_token": csrf_token(client), "request_id": request_id},
    )

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert b"Random Numbers" in response.data
    assert b"2.5" in response.data


def test_download_rejects_bad_request_id(client: FlaskClient) -> None:
    response = client.post(
        "/download/txt",
        data={"csrf_token": csrf_token(client), "request_id": "../../secret"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Invalid request." in response.get_data(as_text=True)


def test_download_rejects_unknown_format(client: FlaskClient) -> None:
    response = client.post(
        "/download/json",
        data={
            "csrf_token": csrf_token(client),
            "request_id": "d37977e8-724f-4d81-8f5a-b39187e667a1",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Unsupported file format." in response.get_data(as_text=True)


def test_download_of_expired_sample_redirects(client: FlaskClient) -> None:
    response = client.post(
        "/download/txt",
        data={
            "csrf_token": csrf_token(client),
            "request_id": "d37977e8-724f-4d81-8f5a-b39187e667a1",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "session has expired" in response.get_data(as_text=True)


def test_generation_reports_store_failure_without_exposing_details(
    client: FlaskClient, app: Flask, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "app.routes.generate_random_variables_with_tests",
        lambda arguments: SAMPLE_RESULT,
    )
    repository = app.extensions["test_sample_repository"]
    repository.fail_save = True

    response = client.post(
        "/generate",
        data={
            "csrf_token": csrf_token(client),
            "distribution_type": "uniform",
            "significance_level": "0.05",
            "sample_size": "3",
            "a": "0",
            "b": "4",
        },
    )

    assert response.status_code == 503
    assert "private connection detail" not in response.get_data(as_text=True)


def test_readiness_reports_unavailable_store_without_leaking_details(
    client: FlaskClient, app: Flask
) -> None:
    repository = app.extensions["test_sample_repository"]
    repository.available = False

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json == {"status": "not_ready"}
    assert "private connection detail" not in response.get_data(as_text=True)


def test_legacy_health_endpoint_reports_dependency_state(client: FlaskClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json == {"status": "healthy", "redis": "connected"}


def test_liveness_does_not_depend_on_redis(client: FlaskClient, app: Flask) -> None:
    app.extensions["test_sample_repository"].available = False

    response = client.get("/live")

    assert response.status_code == 200
    assert response.json == {"status": "alive"}


def test_metrics_endpoint_is_registered(client: FlaskClient) -> None:
    response = client.get("/metrics")

    assert response.status_code == 200
    assert b"flask_http_request_total" in response.data


def test_unknown_route_returns_standard_http_error(client: FlaskClient) -> None:
    response = client.get("/not-a-route")

    assert response.status_code == 404
    payload = response.json
    assert payload is not None
    assert payload["error"]["code"] == "not_found"


def test_unexpected_error_is_standardized_and_does_not_expose_exception(
    app: Flask, client: FlaskClient
) -> None:
    def fail() -> NoReturn:
        raise RuntimeError("internal detail")

    app.add_url_rule("/test-error", "test_error", fail)
    response = client.get("/test-error")

    assert response.status_code == 500
    payload = response.json
    assert payload is not None
    assert payload["error"]["code"] == "internal_server_error"
    assert "internal detail" not in response.get_data(as_text=True)
    assert payload["request_id"] == response.headers["X-Request-ID"]
