"""Validation and conversion of the distribution generation form."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.services.random_variable_generation import GenerationArguments


class GenerationForm(BaseModel):
    """Validated form values for one random-variable generation request."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    distribution_type: str
    significance_level: float = Field(gt=0, lt=1, allow_inf_nan=False)
    sample_size: int = Field(ge=1, le=1_000_000)
    decimal_places: int = Field(default=16, ge=0, le=16)
    a: float | None = Field(default=None, allow_inf_nan=False)
    b: float | None = Field(default=None, allow_inf_nan=False)
    mean: float | None = Field(default=None, allow_inf_nan=False)
    standard_deviation: float | None = Field(default=None, allow_inf_nan=False)
    parameter_1: float | None = Field(default=None, allow_inf_nan=False)
    parameter_2: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="before")
    @classmethod
    def empty_decimals_use_default(cls, values: Any) -> Any:
        """Normalize blank optional fields and retain the precision default."""
        if isinstance(values, Mapping):
            values = dict(values)
            if not str(values.get("decimal_places", "")).strip():
                values["decimal_places"] = 16
            for name in ("a", "b", "mean", "standard_deviation", "parameter_1", "parameter_2"):
                if not str(values.get(name, "")).strip():
                    values[name] = None
        return values

    @model_validator(mode="after")
    def validate_distribution_parameters(self) -> GenerationForm:
        """Validate parameters that depend on the selected distribution."""
        distribution = self.distribution_type

        def required(value: float | None, label: str) -> float:
            if value is None:
                raise ValueError(f'Parameter "{label}" is required.')
            return value

        if not distribution:
            raise ValueError("Select a distribution type.")
        if distribution == "uniform":
            lower = required(self.a, "a")
            upper = required(self.b, "b")
            if lower >= upper:
                raise ValueError(
                    f"For the uniform distribution, a ({lower}) must be less than b ({upper})."
                )
        elif distribution == "normal":
            required(self.mean, "mean")
            if required(self.standard_deviation, "standard deviation") <= 0:
                raise ValueError("Standard deviation must be greater than 0.")
        elif distribution in {"poisson", "exponential"}:
            if required(self.mean, "mean") <= 0:
                raise ValueError("Mean must be greater than 0.")
        elif distribution in {"bernoulli", "geometric"}:
            self._validate_probability(
                required(self.parameter_1, "p"),
                strictly_positive=distribution == "geometric",
            )
        elif distribution in {"binomial", "negative_binomial"}:
            first = required(
                self.parameter_1,
                "n" if distribution == "binomial" else "r",
            )
            self._require_integer(first, "n" if distribution == "binomial" else "r")
            if distribution == "binomial" and first < 0:
                raise ValueError('Parameter "n" must be greater than or equal to 0.')
            if distribution == "negative_binomial" and first <= 0:
                raise ValueError('Parameter "r" must be greater than 0.')
            self._validate_probability(
                required(self.parameter_2, "p"),
                strictly_positive=distribution == "negative_binomial",
            )
        elif distribution in {"beta", "log_normal", "weibull", "gamma", "pareto", "Pareto"}:
            first_label, second_label = {
                "beta": ("alpha", "beta"),
                "log_normal": ("mu", "sigma"),
                "weibull": ("shape", "scale"),
                "gamma": ("shape", "scale"),
                "pareto": ("scale", "shape"),
            }[distribution.lower()]
            first = required(self.parameter_1, first_label)
            second = required(self.parameter_2, second_label)
            if distribution == "log_normal":
                if second <= 0:
                    raise ValueError('Parameter "sigma" must be greater than 0.')
            elif first <= 0 or second <= 0:
                raise ValueError(
                    f'Parameters "{first_label}" and "{second_label}" must be greater than 0.'
                )
        elif distribution in {"chi_square", "student_t"}:
            label = "k" if distribution == "chi_square" else "df"
            value = required(self.parameter_1, label)
            self._require_integer(value, label)
            if value <= 0:
                raise ValueError(f'Parameter "{label}" must be greater than 0.')
        elif distribution == "f":
            for name, parameter in (("df1", self.parameter_1), ("df2", self.parameter_2)):
                degrees = required(parameter, name)
                self._require_integer(degrees, name)
                if degrees <= 0:
                    raise ValueError(f'Parameter "{name}" must be greater than 0.')
        else:
            raise ValueError(f"Unsupported distribution type: {distribution}")
        return self

    @staticmethod
    def _validate_probability(value: float, *, strictly_positive: bool) -> None:
        lower_valid = value > 0 if strictly_positive else value >= 0
        if not lower_valid or value > 1:
            interval = "(0, 1]" if strictly_positive else "[0, 1]"
            raise ValueError(f'Parameter "p" must be in {interval}.')

    @staticmethod
    def _require_integer(value: float, label: str) -> None:
        if not value.is_integer():
            raise ValueError(f'Parameter "{label}" must be an integer.')

    def to_arguments(self) -> GenerationArguments:
        """Convert validated values into the business service input."""
        params: dict[str, int | float]
        distribution = self.distribution_type

        def required(value: float | None) -> float:
            if value is None:
                raise ValueError("A validated distribution parameter is missing.")
            return value

        if distribution == "uniform":
            params = {"a": required(self.a), "b": required(self.b)}
        elif distribution in {"normal", "poisson", "exponential"}:
            params = {"mean": required(self.mean)}
            if distribution == "normal":
                params["standard_deviation"] = required(self.standard_deviation)
        elif distribution in {"bernoulli", "geometric"}:
            params = {"p": required(self.parameter_1)}
        elif distribution in {"binomial", "negative_binomial"}:
            first_name = "n" if distribution == "binomial" else "r"
            params = {
                first_name: int(required(self.parameter_1)),
                "p": required(self.parameter_2),
            }
        elif distribution in {"beta", "log_normal", "weibull", "gamma", "pareto", "Pareto"}:
            param_names = {
                "beta": ("alpha", "beta"),
                "log_normal": ("mu", "sigma"),
                "weibull": ("shape", "scale"),
                "gamma": ("shape", "scale"),
                "pareto": ("scale", "shape"),
            }[distribution.lower()]
            params = {
                param_names[0]: required(self.parameter_1),
                param_names[1]: required(self.parameter_2),
            }
        elif distribution in {"chi_square", "student_t"}:
            params = {
                "k" if distribution == "chi_square" else "df": int(required(self.parameter_1))
            }
        else:
            params = {
                "df1": int(required(self.parameter_1)),
                "df2": int(required(self.parameter_2)),
            }

        return GenerationArguments(
            distribution=distribution,
            significance_level=self.significance_level,
            decimal_places=self.decimal_places,
            sample_size=self.sample_size,
            parameters=params,
        )


_FIELD_LABELS = {
    "distribution_type": "distribution type",
    "significance_level": "significance level",
    "sample_size": "sample size",
    "decimal_places": "decimal places",
    "a": "a",
    "b": "b",
    "mean": "mean",
    "standard_deviation": "standard deviation",
    "parameter_1": "parameter 1",
    "parameter_2": "parameter 2",
}


def parse_generation_input(values: Mapping[str, Any]) -> GenerationArguments:
    """Validate form data and return business-layer arguments."""
    try:
        return GenerationForm.model_validate(values).to_arguments()
    except ValidationError as exc:
        first_error = exc.errors(include_url=False)[0]
        field = str(first_error["loc"][0]) if first_error["loc"] else ""
        if first_error["type"] == "value_error":
            message = str(first_error["msg"]).removeprefix("Value error, ")
        elif first_error["type"] in {
            "float_parsing",
            "int_parsing",
            "int_from_float",
            "finite_number",
        }:
            message = f'The field "{_FIELD_LABELS.get(field, "provided")}" must be a valid number.'
        elif first_error["type"] == "missing":
            message = f'The parameter "{_FIELD_LABELS.get(field, "required")}" is required.'
        else:
            message = f'The field "{_FIELD_LABELS.get(field, "provided")}" is invalid.'
        raise ValueError(message) from exc
