"""HTTP routes for generating, viewing, and exporting random samples."""

from __future__ import annotations

import logging
import math
import uuid
from typing import cast

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from redis.exceptions import RedisError
from werkzeug.wrappers import Response

from app.extensions import limiter
from app.repositories.generated_samples import GeneratedSampleRepository
from app.services.exporter import export_numbers
from app.services.generation_input import parse_generation_input
from app.services.random_variable_generation import (
    generate_random_variables_with_tests,
)

bp = Blueprint("main", __name__)
logger = logging.getLogger(__name__)
DATA_EXPIRATION_TIME = 3600


def _sample_repository() -> GeneratedSampleRepository:
    """Return the repository configured by the application factory."""
    return cast(
        GeneratedSampleRepository,
        current_app.extensions["generated_sample_repository"],
    )


@bp.route("/")
def index() -> str:
    """Render the distribution form."""
    return render_template("index.html")


@bp.route("/generate", methods=["POST"])
@limiter.limit("10 per minute")
def generate() -> Response | str | tuple[Response | str, int]:
    """Generate a sample, run goodness-of-fit tests, and render the results."""
    try:
        args = parse_generation_input(request.form)
        result = generate_random_variables_with_tests(args)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("main.index"))

    request_id = str(uuid.uuid4())
    try:
        _sample_repository().save(
            request_id,
            result["numbers"],
            expiration_seconds=DATA_EXPIRATION_TIME,
        )
    except RedisError as exc:
        logger.error("Could not save generated sample (%s)", type(exc).__name__)
        return (
            render_template(
                "error.html",
                message="Unable to save the generated results. Please try again.",
            ),
            503,
        )

    decimals = args.decimal_places
    displayed_numbers: list[str] = []
    for number in result["numbers"][:100]:
        if decimals < 16 and isinstance(number, float):
            factor = 10**decimals
            truncated = math.trunc(number * factor) / factor
            displayed_numbers.append(f"{truncated:.{decimals}f}")
        else:
            displayed_numbers.append(str(number))

    return render_template(
        "results.html",
        numbers=displayed_numbers,
        request_id=request_id,
        is_discrete_sample=result["is_discrete_sample"],
        null_hypothesis=result["null_hypothesis"],
        chi_square_table=result["chi_square_table"],
        chi_square_metadata=result["chi_square_metadata"],
        ks_metadata=result["ks_metadata"],
        ks_table=result["ks_table"],
        intervals=result.get("intervals", []),
        observed_frequencies=result.get("observed_frequencies", []),
        expected_frequencies=result.get("expected_frequencies", []),
    )


@bp.route("/download/<file_format>", methods=["POST"])
@limiter.limit("30 per minute")
def download(file_format: str) -> Response | str | tuple[Response | str, int]:
    """Download a generated sample as CSV or TXT."""
    if file_format not in {"csv", "txt"}:
        flash("Unsupported file format. Use 'csv' or 'txt'.", "danger")
        return redirect(url_for("main.index"))

    request_id = request.form.get("request_id", "")
    try:
        uuid.UUID(request_id)
    except (ValueError, AttributeError):
        flash("Invalid request.", "warning")
        return redirect(url_for("main.index"))

    try:
        numbers = _sample_repository().get(request_id)
    except RedisError as exc:
        logger.error("Could not retrieve generated sample (%s)", type(exc).__name__)
        return (
            render_template(
                "error.html",
                message="Unable to retrieve the results. Please try again.",
            ),
            503,
        )

    if numbers is None:
        flash(
            "There is no data to download, or the session has expired. "
            "Please generate a new sample.",
            "warning",
        )
        return redirect(url_for("main.index"))

    return export_numbers(
        numbers=numbers,
        file_format=file_format,
        file_name="random_numbers",
        header="Random Numbers",
    )
