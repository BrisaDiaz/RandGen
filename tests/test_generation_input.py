"""Tests for validation and normalization of generation form data."""

from __future__ import annotations

import pytest

from app.services.generation_input import parse_generation_input
from app.services.random_variable_generation import (
    generate_random_variables_with_tests,
)


@pytest.mark.parametrize(
    ("distribution", "extra", "expected_parameters"),
    [
        ("uniform", {"a": "0", "b": "4"}, {"a": 0.0, "b": 4.0}),
        (
            "normal",
            {"mean": "2", "standard_deviation": "1"},
            {"mean": 2.0, "standard_deviation": 1.0},
        ),
        ("poisson", {"mean": "3"}, {"mean": 3.0}),
        ("exponential", {"mean": "3"}, {"mean": 3.0}),
        ("bernoulli", {"parameter_1": "0.5"}, {"p": 0.5}),
        ("binomial", {"parameter_1": "5", "parameter_2": "0.5"}, {"n": 5, "p": 0.5}),
        ("geometric", {"parameter_1": "0.5"}, {"p": 0.5}),
        (
            "negative_binomial",
            {"parameter_1": "3", "parameter_2": "0.25"},
            {"r": 3, "p": 0.25},
        ),
        ("beta", {"parameter_1": "2", "parameter_2": "4"}, {"alpha": 2.0, "beta": 4.0}),
        ("chi_square", {"parameter_1": "4"}, {"k": 4}),
        ("student_t", {"parameter_1": "5"}, {"df": 5}),
        ("f", {"parameter_1": "4", "parameter_2": "6"}, {"df1": 4, "df2": 6}),
        ("log_normal", {"parameter_1": "1", "parameter_2": "0.5"}, {"mu": 1.0, "sigma": 0.5}),
        ("weibull", {"parameter_1": "2", "parameter_2": "3"}, {"shape": 2.0, "scale": 3.0}),
        ("gamma", {"parameter_1": "2", "parameter_2": "3"}, {"shape": 2.0, "scale": 3.0}),
        ("Pareto", {"parameter_1": "2", "parameter_2": "3"}, {"scale": 2.0, "shape": 3.0}),
    ],
)
def test_all_supported_distributions_map_to_business_arguments(
    distribution: str,
    extra: dict[str, str],
    expected_parameters: dict[str, int | float],
) -> None:
    form = {
        "distribution_type": distribution,
        "significance_level": "0.05",
        "sample_size": "25",
        **extra,
    }

    arguments = parse_generation_input(form)

    assert arguments.distribution == distribution
    assert arguments.parameters == expected_parameters
    assert arguments.sample_size == 25
    assert arguments.decimal_places == 16


@pytest.mark.parametrize(
    ("form", "message"),
    [
        (
            {
                "distribution_type": "normal",
                "significance_level": "0.05",
                "sample_size": "10",
                "mean": "0",
                "standard_deviation": "0",
            },
            "Standard deviation must be greater than 0.",
        ),
        (
            {
                "distribution_type": "uniform",
                "significance_level": "0.05",
                "sample_size": "10",
                "a": "2",
                "b": "1",
            },
            "For the uniform distribution, a (2.0) must be less than b (1.0).",
        ),
        (
            {
                "distribution_type": "normal",
                "significance_level": "nan",
                "sample_size": "10",
                "mean": "0",
                "standard_deviation": "1",
            },
            'The field "significance level" must be a valid number.',
        ),
    ],
)
def test_invalid_form_values_raise_clear_validation_errors(
    form: dict[str, str], message: str
) -> None:
    with pytest.raises(ValueError) as error:
        parse_generation_input(form)
    assert str(error.value) == message


def test_uniform_sample_generation_runs_statistics_end_to_end() -> None:
    arguments = parse_generation_input(
        {
            "distribution_type": "uniform",
            "significance_level": "0.05",
            "sample_size": "50",
            "a": "0",
            "b": "10",
        }
    )

    result = generate_random_variables_with_tests(arguments)

    assert len(result["numbers"]) == 50
    assert result["chi_square_metadata"]["sample_size"] == 50
    assert result["ks_metadata"]["sample_size"] == 50
