import math
import random
from abc import ABC, abstractmethod


def get_rnd(decimal_places: int | None = 16) -> float:
    """Generate a random number in the interval [0, 1)."""
    return round(random.random(), 16)


def generate_numbers(
    generator: "RandomVariableGenerator", sample_size_total: int, decimal_places: int | None = 16
) -> list[float | int]:
    """Generate a fixed-size sample using a distribution generator.

    Args:
        generator: Distribution generator.
        sample_size_total: Number of values to generate.
        decimal_places: Decimal places to retain for generated values.

    Returns:
        List[float]: Generated values.
    """

    numbers: list[float | int] = []

    for _ in range(sample_size_total):
        number = generator.generate_number()
        if isinstance(number, (int, float)):
            numbers.append(round(number, decimal_places) if isinstance(number, float) else number)

    return numbers


def generate_numbers_in_pairs(
    generator: "RandomVariableGenerator", sample_size_total: int, decimal_places: int | None = 16
) -> list[float]:
    """Generate values in pairs when the generator returns tuples.

    Args:
        generator: Distribution generator.
        sample_size_total: Number of values to generate.
        decimal_places: Decimal places to retain for generated values.

    Returns:
        List[float]: Generated values.
    """

    numbers: list[float] = []
    number_count = 0

    # Generate pairs for as many complete pairs as possible.
    for _ in range(sample_size_total // 2):
        result = generator.generate_number()

        if isinstance(result, tuple) and len(result) == 2:
            number1, number2 = result
            numbers.extend(
                [
                    round(number1, decimal_places) if isinstance(number1, float) else number1,
                    round(number2, decimal_places) if isinstance(number2, float) else number2,
                ]
            )
            number_count += 2

    # Generate one additional value if the requested sample size is odd.
    if number_count < sample_size_total:
        result = generator.generate_number()

        if isinstance(result, tuple):
            numbers.append(result[0])  # Use only the first value.

    return numbers


class RandomVariableGenerator(ABC):
    """Abstract base class for distribution generators."""

    @abstractmethod
    def generate_number(self) -> float | tuple[float, float]:
        """Generate a random value according to the selected distribution.

        Returns:
            Union[float, Tuple[float, float]]: A generated value or pair.
        """
        pass

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[float]:
        """Generate a fixed-size sample of random values.

        Args:
            sample_size: Number of values to generate.
            decimal_places: Decimal places (0-16); if None, use full precision.

        Returns:
            List[float]: Generated values.
        """
        return generate_numbers(self, sample_size, decimal_places)


class UniformGenerator(RandomVariableGenerator):
    """Generate random values from a uniform distribution."""

    def __init__(self, a: float, b: float) -> None:
        self.a = a
        self.b = b

    def generate_number(self) -> float:
        rnd = get_rnd()
        return self.a + rnd * (self.b - self.a)

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[float]:
        return generate_numbers(self, sample_size, decimal_places)


class ExponentialGenerator(RandomVariableGenerator):
    """Generate random values from an exponential distribution."""

    def __init__(self, mean: float) -> None:
        self.mean = mean  # mean = 1/lambda

    def generate_number(self) -> float:
        rnd = get_rnd()
        return -self.mean * math.log(1 - rnd)

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[float]:
        return generate_numbers(self, sample_size, decimal_places)


class PoissonGenerator(RandomVariableGenerator):
    """Generate random values from a Poisson distribution."""

    def __init__(self, mean: float) -> None:
        self.mean = mean

    def generate_number(self) -> int:
        p = 1.0
        x = -1
        a = math.exp(-self.mean)

        while True:
            u = get_rnd()
            p = p * u
            x = x + 1
            if p < a:
                break

        return int(x)

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[int]:
        return generate_numbers(self, sample_size, decimal_places)


class NormalGenerator(RandomVariableGenerator):
    """Generate random values from a normal distribution."""

    def __init__(self, mean: float, standard_deviation: float) -> None:
        self.mean = mean
        self.standard_deviation = standard_deviation

    def generate_number(self) -> tuple[float, float]:
        rnd1 = get_rnd()
        rnd2 = get_rnd()

        a = math.sqrt(-2 * math.log(1 - rnd1))
        b = 2 * math.pi * rnd2

        z1 = a * math.cos(b)
        z2 = a * math.sin(b)

        n1 = self.mean + self.standard_deviation * z1
        n2 = self.mean + self.standard_deviation * z2

        return (n1, n2)

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[float]:
        return generate_numbers_in_pairs(self, sample_size, decimal_places)


class BernoulliGenerator(RandomVariableGenerator):
    """Distribution Bernoulli: Success (1) with probability p, Failure (0) with 1-p."""

    def __init__(self, p: float) -> None:
        if not (0 <= p <= 1):
            raise ValueError("p must be between 0 and 1.")
        self.p = p

    def generate_number(self) -> int:
        return 1 if get_rnd() < self.p else 0

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[int]:
        return generate_numbers(self, sample_size, decimal_places)


class BinomialGenerator(RandomVariableGenerator):
    """Generate values from a binomial distribution."""

    def __init__(self, n: int, p: float) -> None:
        if n < 0:
            raise ValueError("n must be greater than or equal to 0.")
        if not (0 <= p <= 1):
            raise ValueError("p must be between 0 and 1.")
        self.n = n
        self.p = p

    def generate_number(self) -> int:
        successes = 0
        for _ in range(self.n):
            if get_rnd() < self.p:
                successes += 1
        return successes

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[int]:
        return generate_numbers(self, sample_size, decimal_places)


class GeometricGenerator(RandomVariableGenerator):
    """Generate values from a geometric distribution."""

    def __init__(self, p: float) -> None:
        if not (0 < p <= 1):
            raise ValueError("p must be in (0, 1]")
        self.p = p
        self.log_q = math.log(1 - p) if p < 1 else float("-inf")

    def generate_number(self) -> int:
        if self.p == 1:
            return 1
        u = min(max(get_rnd(), 1e-12), 1 - 1e-12)
        return math.ceil(math.log(u) / self.log_q)

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[int]:
        return generate_numbers(self, sample_size, decimal_places)


class NegativeBinomialGenerator(RandomVariableGenerator):
    """Generate values from a negative binomial distribution."""

    def __init__(self, r: int, p: float) -> None:
        if r <= 0:
            raise ValueError("r must be greater than 0")
        if not (0 < p <= 1):
            raise ValueError("p must be in (0, 1]")
        self.r = r
        self.p = p
        self.log_q = math.log(1 - p) if p < 1 else None

    def generate_number(self) -> int:
        if self.p == 1:
            return 0
        failures = 0
        for _ in range(self.r):
            u = min(max(get_rnd(), 1e-12), 1 - 1e-12)
            failures += math.ceil(math.log(u) / self.log_q) - 1
        return failures

    def generate_numbers(self, sample_size: int, decimal_places: int | None = 16) -> list[int]:
        return generate_numbers(self, sample_size, decimal_places)


class GammaGenerator(RandomVariableGenerator):
    """Generate values from a gamma distribution."""

    def __init__(self, shape: float, scale: float) -> None:
        if shape <= 0 or scale <= 0:
            raise ValueError("shape and scale must be greater than 0.")
        self.shape = shape
        self.scale = scale

    def generate_number(self) -> float:
        if float(self.shape).is_integer():
            k = int(self.shape)
            prod = 1.0
            for _ in range(k):
                u = min(get_rnd(), 1 - 1e-12)
                prod *= 1 - u
            return -self.scale * math.log(prod)

        d = self.shape - 1 / 3
        c = 1 / math.sqrt(9 * d)
        while True:
            u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
            u2 = get_rnd()
            z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
            v = (1 + c * z) ** 3
            if v > 0:
                u = min(max(get_rnd(), 1e-12), 1 - 1e-12)
                if u < 1 - 0.0331 * (z**4) or math.log(u) < 0.5 * z**2 + d - d * v + d * math.log(
                    v
                ):
                    return self.scale * d * v


class BetaGenerator(RandomVariableGenerator):
    """Beta(alpha, beta) distribution generated from related gamma variables."""

    def __init__(self, alpha: float, beta: float) -> None:
        if alpha <= 0 or beta <= 0:
            raise ValueError("alpha and beta must be greater than 0.")
        self.alpha = alpha
        self.beta = beta
        self._gamma_a = GammaGenerator(shape=alpha, scale=1.0)
        self._gamma_b = GammaGenerator(shape=beta, scale=1.0)

    def generate_number(self) -> float:
        x = self._gamma_a.generate_number()
        y = self._gamma_b.generate_number()
        return x / (x + y)


class ChiSquareGenerator(RandomVariableGenerator):
    """Generate values from a chi-square distribution."""

    def __init__(self, k: int) -> None:
        if k <= 0:
            raise ValueError("k must be greater than 0")
        self.k = k

    def generate_number(self) -> float:
        sum_of_squares = 0.0
        for _ in range(self.k):
            u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
            u2 = get_rnd()
            z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
            sum_of_squares += z**2
        return sum_of_squares


class StudentTGenerator(RandomVariableGenerator):
    """Generate values from a Student t distribution."""

    def __init__(self, df: int) -> None:
        if df <= 0:
            raise ValueError("df must be greater than 0")
        self.df = df
        self._chi2 = ChiSquareGenerator(k=df)

    def generate_number(self) -> float:
        u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
        u2 = get_rnd()
        z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
        v = self._chi2.generate_number()
        return z / math.sqrt(v / self.df)


class FGenerator(RandomVariableGenerator):
    """Generate values from an F distribution with two degrees of freedom."""

    def __init__(self, df1: int, df2: int) -> None:
        if df1 <= 0 or df2 <= 0:
            raise ValueError("df1 and df2 must be greater than 0.")
        self.df1 = df1
        self.df2 = df2
        self._chi2_1 = ChiSquareGenerator(k=df1)
        self._chi2_2 = ChiSquareGenerator(k=df2)

    def generate_number(self) -> float:
        c1 = self._chi2_1.generate_number()
        c2 = self._chi2_2.generate_number()
        return (c1 / self.df1) / (c2 / self.df2)


class LogNormalGenerator(RandomVariableGenerator):
    """Generate values from a log-normal distribution."""

    def __init__(self, mu: float, sigma: float) -> None:
        if sigma <= 0:
            raise ValueError("sigma must be greater than 0")
        self.mu = mu
        self.sigma = sigma

    def generate_number(self) -> float:
        u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
        u2 = get_rnd()
        z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
        return math.exp(self.mu + self.sigma * z)


class WeibullGenerator(RandomVariableGenerator):
    """Generate values from a Weibull distribution."""

    def __init__(self, shape: float, scale: float) -> None:
        if shape <= 0 or scale <= 0:
            raise ValueError("shape and scale must be greater than 0.")
        self.shape = shape
        self.scale = scale

    def generate_number(self) -> float:
        u = min(get_rnd(), 1 - 1e-12)
        return self.scale * ((-math.log(1 - u)) ** (1 / self.shape))


class ParetoGenerator(RandomVariableGenerator):
    """Generate values from a Pareto distribution."""

    def __init__(self, scale: float, shape: float) -> None:
        if scale <= 0 or shape <= 0:
            raise ValueError("scale and shape must be greater than 0.")
        self.scale = scale
        self.shape = shape

    def generate_number(self) -> float:
        u = min(get_rnd(), 1 - 1e-12)
        return self.scale / ((1 - u) ** (1 / self.shape))
