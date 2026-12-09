"""Tests for CSV and TXT sample export formats."""

from flask import Flask

from app.services.exporter import export_numbers


def test_csv_export_includes_header_and_values(app: Flask) -> None:
    with app.test_request_context("/"):
        response = export_numbers(
            [1, 2.5],
            file_format="csv",
            file_name="sample",
            header="Numbers",
        )

    assert response.mimetype == "text/csv"
    assert response.headers["Content-Disposition"] == "attachment; filename=sample.csv"
    response.direct_passthrough = False
    assert response.get_data().decode() == "Numbers\r\n1\r\n2.5\r\n"


def test_txt_export_removes_trailing_zeroes(app: Flask) -> None:
    with app.test_request_context("/"):
        response = export_numbers([1.0, 2.5], file_format="txt")

    assert response.mimetype == "text/plain"
    response.direct_passthrough = False
    assert response.get_data().decode() == "Random\n1\n2.5"
