import math
from abc import ABC, abstractmethod
from typing import NamedTuple

from scipy.stats import (
    bernoulli,
    binom,
    chi2,
    geom,
    lognorm,
    nbinom,
    norm,
    pareto,
    weibull_min,
)
from scipy.stats import (
    beta as beta_dist,
)
from scipy.stats import (
    f as f_dist,
)
from scipy.stats import (
    gamma as gamma_dist,
)
from scipy.stats import (
    t as t_dist,
)

from app.utilities.factorial import factorial


class ExpectedFrequencyArguments(NamedTuple):
    """Arguments for calculating expected frequencies."""

    interval_count: int
    sample_size: int
    lower_bound: float
    upper_bound: float


class Distribution(ABC):
    """Abstract base class for probability distributions."""

    @abstractmethod
    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        """Calculate the expected frequency for the distribution.

        Args:
            args: Arguments used to calculate the expected frequency.

        Returns:
            Expected frequency as a floating-point number.
        """
        pass


class UniformDistribution(Distribution):
    """Uniform probability distribution."""

    def __init__(self, a: float, b: float) -> None:
        self.a = a
        self.b = b

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        """Return the expected frequency for an interval in a uniform distribution."""
        # FE = sample_size / interval_count
        return args.sample_size / args.interval_count


class ExponentialDistribution(Distribution):
    """Exponential probability distribution."""

    def __init__(self, mean: float) -> None:
        self.mean = mean  # mean = 1/lambda

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        """Calculate the expected frequency for an exponential distribution."""
        # lambda = 1/mean
        # P(X <= lower_bound) = 1 - e^(-lower_bound / mean)
        probability_lower_bound = 1 - math.exp(-args.lower_bound / self.mean)
        # P(X <= upper_bound) = 1 - e^(-upper_bound / mean)
        probability_upper_bound = 1 - math.exp(-args.upper_bound / self.mean)

        # FE = P(lower_bound < X <= upper_bound) * sample_size
        return (probability_upper_bound - probability_lower_bound) * args.sample_size


class PoissonDistribution(Distribution):
    """Poisson probability distribution."""

    def __init__(self, mean: float) -> None:
        self.mean = mean  # lambda

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        """Calculate the expected frequency for a Poisson distribution."""
        # Each integer value represents one discrete interval.
        unique_value = args.lower_bound

        # lambda = mean
        # P(X = unique_value) = (lambda^unique_value * e^(-lambda)) / unique_value!
        probability = (math.pow(self.mean, unique_value) * math.exp(-self.mean)) / factorial(
            unique_value
        )

        # FE = P(X = unique_value) * sample_size
        return probability * args.sample_size


class NormalDistribution(Distribution):
    """Distribution normal."""

    def __init__(self, mean: float, standard_deviation: float) -> None:
        self.mean = mean
        self.standard_deviation = standard_deviation

    def calculate_expected_frequency_v1(self, args: ExpectedFrequencyArguments) -> float:
        """Calculate the expected frequency using the class mark."""
        class_mark = (args.lower_bound + args.upper_bound) / 2

        # P(X = class_mark) = (1 / (standard_deviation * sqrt(2 * pi))) *
        #                      e^(-0.5 * ((class_mark - mean) / standard_deviation)^2)
        probability = (
            1
            / (self.standard_deviation * math.sqrt(2 * math.pi))
            * math.exp(-0.5 * ((class_mark - self.mean) / self.standard_deviation) ** 2)
        )

        # FE = P(X = class_mark) * sample_size
        return probability * args.sample_size

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        """Calculate the expected frequency for a normal distribution."""

        # P(X = lower_bound)
        a = norm.cdf(args.lower_bound, loc=self.mean, scale=self.standard_deviation)

        # P(X = upper_bound)
        b = norm.cdf(args.upper_bound, loc=self.mean, scale=self.standard_deviation)

        # Probability of the interval.
        probability = b - a

        # FE = P(X = class_mark) * sample_size
        return probability * args.sample_size


class BernoulliDistribution(Distribution):
    """Bernoulli distribution with support {0, 1}."""

    def __init__(self, p: float) -> None:
        self.p = p

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        k = int(round(args.lower_bound))
        prob = bernoulli.pmf(k, self.p)
        return float(prob * args.sample_size)


class BinomialDistribution(Distribution):
    """Binomial distribution."""

    def __init__(self, n: int, p: float) -> None:
        self.n = n
        self.p = p

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        k = int(round(args.lower_bound))
        prob = binom.pmf(k, self.n, self.p)
        return float(prob * args.sample_size)


class GeometricDistribution(Distribution):
    """Geometric distribution with support {1, 2, ...} (trials until the first success)."""

    def __init__(self, p: float) -> None:
        self.p = p

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        k = int(round(args.lower_bound))
        prob = geom.pmf(k, self.p)
        return float(prob * args.sample_size)


class NegativeBinomialDistribution(Distribution):
    """Negative binomial distribution for failures before r successes."""

    def __init__(self, r: int, p: float) -> None:
        self.r = r
        self.p = p

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        k = int(round(args.lower_bound))
        prob = nbinom.pmf(k, self.r, self.p)
        return float(prob * args.sample_size)


class BetaDistribution(Distribution):
    """Beta distribution on [0, 1]."""

    def __init__(self, alpha: float, beta: float) -> None:
        self.alpha = alpha
        self.beta = beta

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        p_inf = beta_dist.cdf(args.lower_bound, self.alpha, self.beta)
        p_sup = beta_dist.cdf(args.upper_bound, self.alpha, self.beta)
        return float((p_sup - p_inf) * args.sample_size)


class ChiSquareDistribution(Distribution):
    """Chi-square distribution."""

    def __init__(self, k: int) -> None:
        self.k = k

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        p_inf = chi2.cdf(args.lower_bound, df=self.k)
        p_sup = chi2.cdf(args.upper_bound, df=self.k)
        return float((p_sup - p_inf) * args.sample_size)


class StudentTDistribution(Distribution):
    """Student t distribution."""

    def __init__(self, df: int) -> None:
        self.df = df

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        p_inf = t_dist.cdf(args.lower_bound, df=self.df)
        p_sup = t_dist.cdf(args.upper_bound, df=self.df)
        return float((p_sup - p_inf) * args.sample_size)


class FDistribution(Distribution):
    """F distribution with numerator and denominator degrees of freedom."""

    def __init__(self, df1: int, df2: int) -> None:
        self.df1 = df1
        self.df2 = df2

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        p_inf = f_dist.cdf(args.lower_bound, dfn=self.df1, dfd=self.df2)
        p_sup = f_dist.cdf(args.upper_bound, dfn=self.df1, dfd=self.df2)
        return float((p_sup - p_inf) * args.sample_size)


class LogNormalDistribution(Distribution):
    """Log-normal distribution with logarithmic parameters mu and sigma."""

    def __init__(self, mu: float, sigma: float) -> None:
        self.mu = mu
        self.sigma = sigma

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        # In scipy.stats.lognorm, scale = exp(mu) and s = sigma.
        p_inf = lognorm.cdf(args.lower_bound, s=self.sigma, scale=math.exp(self.mu))
        p_sup = lognorm.cdf(args.upper_bound, s=self.sigma, scale=math.exp(self.mu))
        return float((p_sup - p_inf) * args.sample_size)


class WeibullDistribution(Distribution):
    """Weibull distribution with shape and scale parameters."""

    def __init__(self, shape: float, scale: float) -> None:
        self.shape = shape
        self.scale = scale

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        p_inf = weibull_min.cdf(args.lower_bound, c=self.shape, scale=self.scale)
        p_sup = weibull_min.cdf(args.upper_bound, c=self.shape, scale=self.scale)
        return float((p_sup - p_inf) * args.sample_size)


class GammaDistribution(Distribution):
    """Gamma distribution with shape (k) and scale (theta)."""

    def __init__(self, shape: float, scale: float) -> None:
        self.shape = shape
        self.scale = scale

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        p_inf = gamma_dist.cdf(args.lower_bound, a=self.shape, scale=self.scale)
        p_sup = gamma_dist.cdf(args.upper_bound, a=self.shape, scale=self.scale)
        return float((p_sup - p_inf) * args.sample_size)


class ParetoDistribution(Distribution):
    """Pareto distribution with scale (x_m) and shape (alpha)."""

    def __init__(self, scale: float, shape: float) -> None:
        self.scale = scale
        self.shape = shape

    def calculate_expected_frequency(self, args: ExpectedFrequencyArguments) -> float:
        # In scipy.stats.pareto, b = shape and scale = scale (support x >= scale).
        p_inf = pareto.cdf(args.lower_bound, b=self.shape, scale=self.scale)
        p_sup = pareto.cdf(args.upper_bound, b=self.shape, scale=self.scale)
        return float((p_sup - p_inf) * args.sample_size)


# Example usage.
if __name__ == "__main__":
    # Create example arguments.
    args = ExpectedFrequencyArguments(
        interval_count=13, sample_size=150, lower_bound=10, upper_bound=20
    )

    mean = 5
    dev = 2

    # Test distributions.
    uniform = UniformDistribution(10, 50)
    print(f"Uniform expected frequency: {uniform.calculate_expected_frequency(args)}")

    exponential = ExponentialDistribution(mean=mean)
    print(f"Exponential expected frequency: {exponential.calculate_expected_frequency(args)}")

    poisson = PoissonDistribution(mean=mean)
    print(f"Poisson FE: {poisson.calculate_expected_frequency(args)}")

    normal = NormalDistribution(mean=mean, standard_deviation=dev)
    print(f"Normal FE: {normal.calculate_expected_frequency(args)}")
