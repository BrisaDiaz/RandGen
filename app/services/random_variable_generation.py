from typing import NamedTuple

from app.business_logic.distributions import (
    BernoulliDistribution,
    BetaDistribution,
    BinomialDistribution,
    ChiSquareDistribution,
    ExponentialDistribution,
    FDistribution,
    GammaDistribution,
    GeometricDistribution,
    LogNormalDistribution,
    NegativeBinomialDistribution,
    NormalDistribution,
    ParetoDistribution,
    PoissonDistribution,
    StudentTDistribution,
    UniformDistribution,
    WeibullDistribution,
)
from app.business_logic.goodness_of_fit.chi_square_test import ChiSquareTest
from app.business_logic.goodness_of_fit.kolmogorov_smirnov_test import KolmogorovSmirnovTest
from app.business_logic.random_generators import (
    BernoulliGenerator,
    BetaGenerator,
    BinomialGenerator,
    ChiSquareGenerator,
    ExponentialGenerator,
    FGenerator,
    GammaGenerator,
    GeometricGenerator,
    LogNormalGenerator,
    NegativeBinomialGenerator,
    NormalGenerator,
    ParetoGenerator,
    PoissonGenerator,
    StudentTGenerator,
    UniformGenerator,
    WeibullGenerator,
)


class GenerationArguments(NamedTuple):
    """Arguments for generating random variables."""

    distribution: str
    significance_level: float
    decimal_places: int
    sample_size: int
    parameters: dict[str, int | float]


MIN_SAMPLE_SIZE: int = 1
MAX_SAMPLE_SIZE: int = 1_000_000
MAX_DECIMAL_PLACES: int = 16

DISCRETE_DISTRIBUTIONS: set[str] = {
    "poisson",
    "bernoulli",
    "binomial",
    "geometric",
    "negative_binomial",
}


def generate_random_variables_with_tests(args: GenerationArguments) -> dict:
    if args.sample_size < MIN_SAMPLE_SIZE or args.sample_size > MAX_SAMPLE_SIZE:
        raise ValueError(f"Sample size must be between {MIN_SAMPLE_SIZE} and {MAX_SAMPLE_SIZE}.")

    if args.decimal_places < 0 or args.decimal_places > MAX_DECIMAL_PLACES:
        raise ValueError(f"Decimal places must be between 0 and {MAX_DECIMAL_PLACES}.")

    numbers = []
    distribution = None
    distribution_name = ""
    is_discrete_sample = args.distribution in DISCRETE_DISTRIBUTIONS
    estimated_parameter_count = 0
    decimal_places_gen = None if is_discrete_sample else args.decimal_places

    if args.distribution == "uniform":
        a = args.parameters.get("a")
        b = args.parameters.get("b")
        if a is None or b is None:
            raise ValueError("Parameters 'a' and 'b' are required for the uniform distribution.")
        if a >= b:
            raise ValueError(
                f"Invalid uniform distribution parameters: a ({a}) must be less than b ({b})."
            )

        generator = UniformGenerator(a, b)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = UniformDistribution(a, b)
        distribution_name = f"Uniform U({a:.2f}, {b:.2f})"

    elif args.distribution == "normal":
        mean = args.parameters.get("mean")
        standard_deviation = args.parameters.get("standard_deviation")
        if mean is None or standard_deviation is None:
            raise ValueError(
                "Parameters 'mean' and 'standard_deviation' are required for the normal distribution."
            )
        if standard_deviation <= 0:
            raise ValueError(
                f"Invalid normal distribution parameter: standard_deviation ({standard_deviation}) must be greater than 0."
            )

        generator = NormalGenerator(mean, standard_deviation)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = NormalDistribution(mean, standard_deviation)
        distribution_name = f"Normal N({mean:.2f}, {standard_deviation:.2f})"

    elif args.distribution == "poisson":
        mean = args.parameters.get("mean")
        if mean is None:
            raise ValueError("Parameter 'mean' is required for the Poisson distribution.")
        if mean <= 0:
            raise ValueError(
                f"Invalid Poisson distribution parameter: mean ({mean}) must be greater than 0."
            )

        generator = PoissonGenerator(mean)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = PoissonDistribution(mean)
        distribution_name = f"Poisson P({mean:.2f})"

    elif args.distribution == "exponential":
        mean = args.parameters.get("mean")
        if mean is None:
            raise ValueError("Parameter 'mean' is required for the exponential distribution.")
        if mean <= 0:
            raise ValueError(
                f"Invalid exponential distribution parameter: mean ({mean}) must be greater than 0."
            )

        generator = ExponentialGenerator(mean)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = ExponentialDistribution(mean)
        distribution_name = f"Exponential E({mean:.2f})"

    elif args.distribution == "bernoulli":
        p = args.parameters.get("p")
        if p is None:
            raise ValueError("Parameter 'p' is required for the Bernoulli distribution.")
        if not (0 <= p <= 1):
            raise ValueError(
                f"Invalid Bernoulli distribution parameter: p ({p}) must be between 0 and 1."
            )

        generator = BernoulliGenerator(p)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = BernoulliDistribution(p)
        distribution_name = f"Bernoulli Be({p:.2f})"

    elif args.distribution == "binomial":
        n = args.parameters.get("n")
        p = args.parameters.get("p")
        if n is None or p is None:
            raise ValueError("Parameters 'n' and 'p' are required for the binomial distribution.")
        if n < 0 or not (0 <= p <= 1):
            raise ValueError("Invalid binomial distribution parameters: n >= 0 and 0 <= p <= 1.")

        generator = BinomialGenerator(int(n), p)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = BinomialDistribution(int(n), p)
        distribution_name = f"Binomial Bi({int(n)}, {p:.2f})"

    elif args.distribution == "geometric":
        p = args.parameters.get("p")
        if p is None:
            raise ValueError("Parameter 'p' is required for the geometric distribution.")
        if not (0 < p <= 1):
            raise ValueError(
                f"Invalid geometric distribution parameter: p ({p}) must be in (0, 1]."
            )

        generator = GeometricGenerator(p)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = GeometricDistribution(p)
        distribution_name = f"Geometric Geo({p:.2f})"

    elif args.distribution == "negative_binomial":
        r = args.parameters.get("r")
        p = args.parameters.get("p")
        if r is None or p is None:
            raise ValueError(
                "Parameters 'r' and 'p' are required for the negative binomial distribution."
            )
        if r <= 0 or not (0 < p <= 1):
            raise ValueError(
                "Invalid negative binomial distribution parameters: r > 0 and 0 < p <= 1."
            )

        generator = NegativeBinomialGenerator(int(r), p)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = NegativeBinomialDistribution(int(r), p)
        distribution_name = f"Negative binomial NB({int(r)}, {p:.2f})"

    elif args.distribution == "beta":
        alpha = args.parameters.get("alpha")
        beta = args.parameters.get("beta")
        if alpha is None or beta is None:
            raise ValueError(
                "Parameters 'alpha' and 'beta' are required for the beta distribution."
            )
        if alpha <= 0 or beta <= 0:
            raise ValueError(
                "Invalid beta distribution parameters: alpha and beta must be greater than 0."
            )

        generator = BetaGenerator(alpha, beta)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = BetaDistribution(alpha, beta)
        distribution_name = f"Beta({alpha:.2f}, {beta:.2f})"

    elif args.distribution == "chi_square":
        k = args.parameters.get("k")
        if k is None:
            raise ValueError("Parameter 'k' is required for the chi-square distribution.")
        if k <= 0:
            raise ValueError("Invalid chi-square distribution parameter: k must be greater than 0.")

        generator = ChiSquareGenerator(int(k))
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = ChiSquareDistribution(int(k))
        distribution_name = f"Chi-square χ²({int(k)})"

    elif args.distribution == "student_t":
        df = args.parameters.get("df")
        if df is None:
            raise ValueError("Parameter 'df' is required for the Student t distribution.")
        if df <= 0:
            raise ValueError("Invalid Student t distribution parameter: df must be greater than 0.")

        generator = StudentTGenerator(int(df))
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = StudentTDistribution(int(df))
        distribution_name = f"Student t({int(df)})"

    elif args.distribution == "f":
        df1 = args.parameters.get("df1")
        df2 = args.parameters.get("df2")
        if df1 is None or df2 is None:
            raise ValueError("Parameters 'df1' and 'df2' are required for the F distribution.")
        if df1 <= 0 or df2 <= 0:
            raise ValueError(
                "Invalid F distribution parameters: df1 and df2 must be greater than 0."
            )

        generator = FGenerator(int(df1), int(df2))
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = FDistribution(int(df1), int(df2))
        distribution_name = f"F({int(df1)}, {int(df2)})"

    elif args.distribution == "log_normal":
        mu = args.parameters.get("mu")
        sigma = args.parameters.get("sigma")
        if mu is None or sigma is None:
            raise ValueError(
                "Parameters 'mu' and 'sigma' are required for the log-normal distribution."
            )
        if sigma <= 0:
            raise ValueError(
                "Invalid log-normal distribution parameter: sigma must be greater than 0."
            )

        generator = LogNormalGenerator(mu, sigma)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = LogNormalDistribution(mu, sigma)
        distribution_name = f"Log-Normal LN({mu:.2f}, {sigma:.2f})"

    elif args.distribution == "weibull":
        shape = args.parameters.get("shape")
        scale = args.parameters.get("scale")
        if shape is None or scale is None:
            raise ValueError(
                "Parameters 'shape' and 'scale' are required for the Weibull distribution."
            )
        if shape <= 0 or scale <= 0:
            raise ValueError(
                "Invalid Weibull distribution parameters: shape and scale must be greater than 0."
            )

        generator = WeibullGenerator(shape, scale)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = WeibullDistribution(shape, scale)
        distribution_name = f"Weibull W({shape:.2f}, {scale:.2f})"

    elif args.distribution == "gamma":
        shape = args.parameters.get("shape")
        scale = args.parameters.get("scale")
        if shape is None or scale is None:
            raise ValueError(
                "Parameters 'shape' and 'scale' are required for the gamma distribution."
            )
        if shape <= 0 or scale <= 0:
            raise ValueError(
                "Invalid gamma distribution parameters: shape and scale must be greater than 0."
            )

        generator = GammaGenerator(shape, scale)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = GammaDistribution(shape, scale)
        distribution_name = f"Gamma Γ({shape:.2f}, {scale:.2f})"

    elif args.distribution == "Pareto":
        scale = args.parameters.get("scale")
        shape = args.parameters.get("shape")
        if scale is None or shape is None:
            raise ValueError(
                "Parameters 'scale' and 'shape' are required for the Pareto distribution."
            )
        if scale <= 0 or shape <= 0:
            raise ValueError(
                "Invalid Pareto distribution parameters: scale and shape must be greater than 0."
            )

        generator = ParetoGenerator(scale, shape)
        numbers = generator.generate_numbers(args.sample_size, decimal_places=decimal_places_gen)
        distribution = ParetoDistribution(scale, shape)
        distribution_name = f"Pareto Pa({scale:.2f}, {shape:.2f})"

    else:
        raise ValueError(f"Unsupported distribution type: {args.distribution}")

    intervals = []
    observed_frequencies = []
    expected_frequencies = []

    chi_square_test = ChiSquareTest(
        sample=numbers,
        distribution=distribution,
        estimated_parameter_count=estimated_parameter_count,
        significance_level=args.significance_level,
    )

    result_chi_square = chi_square_test.run_test(is_distribution_discrete=is_discrete_sample)

    chi_square_metadata = {
        "chi_square_statistic": result_chi_square.chi_square_statistic,
        "critical_chi_square": result_chi_square.critical_chi_square,
        "significance_level": result_chi_square.significance_level,
        "degrees_of_freedom": result_chi_square.degrees_of_freedom,
        "interval_count": result_chi_square.interval_count,
        "rejects_null_hypothesis": result_chi_square.rejects_null_hypothesis,
        "sample_size": result_chi_square.sample_size,
    }
    chi_square_table = []

    for i in range(result_chi_square.interval_count):
        interval_data = result_chi_square.matrix[i]
        lower_bound = interval_data[0]
        upper_bound = interval_data[1]
        fe = interval_data[3]
        fo = interval_data[2]
        statistic = interval_data[4]
        cumulative_statistic = interval_data[5]

        if is_discrete_sample:
            if lower_bound == upper_bound:
                interval_label = f"{int(lower_bound)}"
            else:
                interval_label = f"[{int(lower_bound)}, {int(upper_bound)}]"
        else:
            if i == result_chi_square.interval_count - 1:
                interval_label = f"[{lower_bound:.2f}, {upper_bound:.2f}]"
            else:
                interval_label = f"[{lower_bound:.2f}, {upper_bound:.2f})"

        chi_square_table.append(
            {
                "INTERVAL": interval_label,
                "FO": f"{int(fo)}",
                "FE": f"{fe:.2f}",
                "C": f"{statistic:.2f}",
                "Cac": f"{cumulative_statistic:.2f}",
            }
        )

        intervals.append(interval_label)
        observed_frequencies.append(fo)
        expected_frequencies.append(round(fe, 2))

    ks_metadata = {}
    ks_table = []
    if not is_discrete_sample:
        ks_test = KolmogorovSmirnovTest(
            sample=numbers,
            distribution=distribution,
            significance_level=args.significance_level,
        )
        result_ks = ks_test.run_test()

        ks_metadata = {
            "ks_statistic": result_ks.ks_statistic,
            "critical_ks": result_ks.critical_ks,
            "significance_level": result_ks.significance_level,
            "degrees_of_freedom": result_ks.degrees_of_freedom,
            "interval_count": result_ks.interval_count,
            "rejects_null_hypothesis": result_ks.rejects_null_hypothesis,
            "sample_size": result_ks.sample_size,
        }

        for i in range(result_ks.interval_count):
            interval_data = result_ks.matrix[i]
            lower_bound = interval_data[0]
            upper_bound = interval_data[1]
            interval_label = f"[{lower_bound:.2f}, {upper_bound:.2f})"
            fo = interval_data[2]
            fe = interval_data[3]
            po = interval_data[4]
            pe = interval_data[5]
            poac = interval_data[6]
            peac = interval_data[7]
            difference = interval_data[8]
            maximum_difference = interval_data[9]

            if i == result_ks.interval_count - 1:
                interval_label = f"[{lower_bound:.2f}, {upper_bound:.2f}]"

            ks_table.append(
                {
                    "INTERVAL": interval_label,
                    "FO": f"{int(fo)}",
                    "FE": f"{fe:.2f}",
                    "PO": f"{po:.2f}",
                    "PE": f"{pe:.2f}",
                    "POac": f"{poac:.2f}",
                    "PEac": f"{peac:.2f}",
                    "DIFFERENCE": f"{difference:.2f}",
                    "MAX_DIFFERENCE": f"{maximum_difference:.2f}",
                }
            )

    return {
        "numbers": numbers,
        "null_hypothesis": f"Generated values follow a {distribution_name} distribution",
        "chi_square_metadata": chi_square_metadata,
        "chi_square_table": chi_square_table,
        "ks_metadata": ks_metadata,
        "ks_table": ks_table,
        "intervals": intervals,
        "observed_frequencies": observed_frequencies,
        "expected_frequencies": expected_frequencies,
        "histogram": None,
        "is_discrete_sample": is_discrete_sample,
    }
