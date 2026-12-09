import math

from scipy.stats import ksone

from app.business_logic.distributions import (
    Distribution,
    ExpectedFrequencyArguments,
)
from app.utilities.prime_numbers import next_prime_number


class KolmogorovSmirnovTestResult:
    """Result of the test of Kolmogorov-Smirnov."""

    def __init__(
        self,
        ks_statistic: float,
        critical_ks: float,
        degrees_of_freedom: int,
        significance_level: float,
        sample_size: int,
        interval_count: int,
        matrix: list[list[float]],
        rejects_null_hypothesis: bool,
    ) -> None:
        self.ks_statistic = ks_statistic
        self.critical_ks = critical_ks
        self.degrees_of_freedom = degrees_of_freedom
        self.significance_level = significance_level
        self.sample_size = sample_size
        self.interval_count = interval_count
        self.matrix = matrix
        self.rejects_null_hypothesis = rejects_null_hypothesis

    def __repr__(self) -> str:
        return (
            f"KolmogorovSmirnovTestResult("
            f"KS_calc={self.ks_statistic:.4f}, "
            f"KS_crit={self.critical_ks:.4f}, "
            f"degrees_of_freedom={self.degrees_of_freedom}, "
            f"n={self.sample_size}, "
            f"rejects_null_hypothesis={self.rejects_null_hypothesis})"
        )


class KolmogorovSmirnovTest:
    """Class for run the test of goodness of fit Kolmogorov-Smirnov."""

    def __init__(
        self,
        sample: list[float],
        significance_level: float,
        distribution: Distribution,
    ) -> None:
        """
        Args:
            sample: Numbers to analyze.
            sample_size: Number of observations (N).
            distribution: The theoretical distribution under the null hypothesis.
        """
        self.sample = sorted(sample)
        self.sample_size = len(sample)
        self.significance_level = significance_level
        self.distribution = distribution
        self.interval_count = next_prime_number(round(math.sqrt(self.sample_size)))

        self.matrix: list[list[float]] = []
        # [lower_bound, upper_bound, FO, FE, PO, PE, POac, PEac, difference, maximum_difference]
        self.ks_statistic: float = 0.0
        self.critical_ks: float = 0.0

    def _calculate_continuous_matrix(self) -> None:
        """Create equal-width intervals for a continuous distribution."""
        matrix: list[list[float]] = []
        min_sample = min(self.sample)
        max_sample = max(self.sample)
        interval_width = (max_sample - min_sample) / self.interval_count

        for i in range(self.interval_count):
            lower_bound = min_sample + i * interval_width
            upper_bound = lower_bound + interval_width
            # [lower, upper, FO, FE, PO, PE, POac, PEac, difference, maximum_difference]
            matrix.append([lower_bound, upper_bound, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])

        self.matrix = matrix

    def _calculate_frequencies(self) -> None:
        """Calculate observed and expected frequencies."""
        # Calculate frequency observed (FO)
        for number in self.sample:
            for row in self.matrix:
                lower_bound, upper_bound = row[0], row[1]
                # The upper bound is exclusive.
                if lower_bound <= number < upper_bound:
                    row[2] += 1  # Increment FO
                    break

        # Calculate frequency expected (FE) for each interval
        for row in self.matrix:
            lower_bound, upper_bound = row[0], row[1]

            args = ExpectedFrequencyArguments(
                interval_count=self.interval_count,
                sample_size=self.sample_size,
                lower_bound=lower_bound,
                upper_bound=upper_bound,
            )

            fe = self.distribution.calculate_expected_frequency(args)
            row[3] = fe  # Save FE

    def _combine_intervals(self, index: int) -> None:
        """Combine an interval with the next one when its expected frequency is below 5."""
        if index >= len(self.matrix) - 1:
            # Combine the last interval with the previous one.
            index = len(self.matrix) - 2
            if index < 0:
                return

        current = self.matrix[index]
        following = self.matrix[index + 1]

        current[1] = following[1]
        current[2] += following[2]
        current[3] += following[3]

        self.matrix.pop(index + 1)

        self.interval_count = len(self.matrix)

        if current[3] < 5:
            self._combine_intervals(index)

    def _combine_intervals_by_expected_frequency(self) -> None:
        """Combine intervals with expected frequencies below 5."""
        i = 0
        while i < len(self.matrix):
            if self.matrix[i][3] < 5:
                self._combine_intervals(i)
                # Do not increment i because the indices changed.
            else:
                i += 1

    def _calculate_probabilities_and_cumulatives(self) -> None:
        """Calculate observed/expected probabilities, cumulative values, and differences."""
        n = self.sample_size
        cumulative_po = 0.0
        cumulative_pe = 0.0
        maximum_difference = 0.0

        for row in self.matrix:
            # Calculate relative frequencies.
            po = row[2] / n
            pe = row[3] / n
            row[4] = po  # PO
            row[5] = pe  # PE

            cumulative_po += po
            cumulative_pe += pe
            row[6] = cumulative_po
            row[7] = cumulative_pe

            difference = abs(cumulative_po - cumulative_pe)
            row[8] = difference

            if difference > maximum_difference:
                maximum_difference = difference
            row[9] = maximum_difference

        self.ks_statistic = maximum_difference

    def _calculate_critical_ks(self) -> None:
        """Calculate the KS critical value, using an asymptotic approximation for large samples."""
        n = self.sample_size
        alpha = self.significance_level

        # Asymptotic coefficients for common significance levels.
        coefficients = {
            0.2: 1.07,
            0.1: 1.22,
            0.05: 1.36,
            0.02: 1.52,
            0.01: 1.63,
            0.005: 1.73,
            0.002: 1.85,
            0.001: 1.95,
        }

        if n <= 30:
            # Use exact ksone values for small samples.
            self.critical_ks = ksone.ppf(1 - alpha / 2, n)
        else:
            # Use an asymptotic approximation for large samples.
            if alpha in coefficients:
                c_alpha = coefficients[alpha]
            else:
                ordered_alphas = sorted(coefficients)
                closest_alpha = min(ordered_alphas, key=lambda x: abs(x - alpha))
                c_alpha = coefficients[closest_alpha]

            self.critical_ks = c_alpha / math.sqrt(n)

    def run_test(self) -> KolmogorovSmirnovTestResult:
        """
        Run the complete Kolmogorov-Smirnov goodness-of-fit test.

        Returns:
            The test result and its interval matrix.
        """
        # 1. Calculate matrix of intervals
        self._calculate_continuous_matrix()

        # 2. Calculate frequencies (FO, FE).
        self._calculate_frequencies()

        # 3. Combine intervals with expected frequencies below 5.
        self._combine_intervals_by_expected_frequency()

        # 4. Calculate probabilities, cumulative values, and statistics.
        self._calculate_probabilities_and_cumulatives()

        # 5. Calculate value critical
        self._calculate_critical_ks()

        # 6. Decision
        rejects_null_hypothesis = self.ks_statistic > self.critical_ks

        return KolmogorovSmirnovTestResult(
            ks_statistic=self.ks_statistic,
            critical_ks=self.critical_ks,
            degrees_of_freedom=self.interval_count - 1,
            sample_size=self.sample_size,
            interval_count=self.interval_count,
            significance_level=self.significance_level,
            matrix=self.matrix,
            rejects_null_hypothesis=rejects_null_hypothesis,
        )


# Example usage.
if __name__ == "__main__":
    import random

    from app.business_logic.distributions import (
        ExponentialDistribution,
        NormalDistribution,
        UniformDistribution,
    )
    from app.business_logic.random_generators import (
        ExponentialGenerator,
        NormalGenerator,
        UniformGenerator,
    )

    # Set a seed for reproducibility.
    random.seed(42)
    ALPHA = 0.001

    # ============================================================
    # EXAMPLE 1: UNIFORM
    # ============================================================
    print("\n" + "=" * 110)
    print("EXAMPLE 1: UNIFORM U(0, 10)")
    print("=" * 110)

    # Generate a random sample from the uniform distribution.
    print("\n▶ Generating a random sample with UniformGenerator...")
    gen_uniform = UniformGenerator(0, 10)
    uniform_sample = gen_uniform.generate_numbers(200)
    print(f"   Generated sample: {len(uniform_sample)} values")
    print(f"   First 10: {[round(x, 2) for x in uniform_sample[:10]]}")

    # Create the theoretical uniform distribution under the null hypothesis.
    distribution_uniform = UniformDistribution(a=0, b=10)

    # Run test KS
    print("\n▶ Running the Kolmogorov-Smirnov test...")
    uniform_ks_test = KolmogorovSmirnovTest(
        sample=uniform_sample,
        sample_size=len(uniform_sample),
        significance_level=ALPHA,
        distribution=distribution_uniform,
    )

    result_uniform = uniform_ks_test.run_test()

    print("\n▶ RESULT TEST KS - UNIFORM:")
    print(f"   Calculated KS = {result_uniform.ks_statistic:.4f}")
    print(f"   Critical KS (α={ALPHA}) = {result_uniform.critical_ks:.4f}")
    print(f"   Degrees of freedom = {result_uniform.degrees_of_freedom}")
    print(f"   Significance level = {result_uniform.significance_level}")
    print(f"   Number of intervals = {result_uniform.interval_count}")
    print(
        f"   Decision: {'Reject H₀' if result_uniform.rejects_null_hypothesis else 'Do not reject H₀'}"
    )
    print(
        f"   Interpretation: The data {'do not follow' if result_uniform.rejects_null_hypothesis else 'follow'} a uniform distribution"
    )

    print("\n▶ Matrix of intervals:")
    print(
        f"{'Interval':>15} {'FO':>6} {'FE':>10} {'PO':>10} {'PE':>10} {'POac':>10} {'PEac':>10} {'|PEac - PEac|':>10} {'MAX':>10}"
    )
    print("-" * 110)

    n = len(uniform_sample)
    for i, row in enumerate(result_uniform.matrix):
        if i < len(result_uniform.matrix) - 1:
            # Intermediate intervals: [lower, upper).
            print(
                f"  [{row[0]:.2f} - {row[1]:.2f}) "
                f"{row[2]:>6.0f} {row[3]:>10.2f} "
                f"{row[4]:>10.4f} {row[5]:>10.4f} "
                f"{row[6]:>10.4f} {row[7]:>10.4f} "
                f"{row[8]:>10.4f} {row[9]:>10.4f}"
            )
        else:
            # Last interval: [lower, upper] (inclusive).
            print(
                f"  [{row[0]:.2f} - {row[1]:.2f}] "
                f"{row[2]:>6.0f} {row[3]:>10.2f} "
                f"{row[4]:>10.4f} {row[5]:>10.4f} "
                f"{row[6]:>10.4f} {row[7]:>10.4f} "
                f"{row[8]:>10.4f} {row[9]:>10.4f}"
            )

    # ============================================================
    # EXAMPLE 2: NORMAL
    # ============================================================
    print("\n" + "=" * 110)
    print("EXAMPLE 2: NORMAL N(μ=5, σ=2)")
    print("=" * 110)

    # Generate a random sample from the normal distribution.
    print("\n▶ Generating a random sample with NormalGenerator...")
    gen_normal = NormalGenerator(5, 2)
    normal_sample = gen_normal.generate_numbers(200)
    print(f"   Generated sample: {len(normal_sample)} values")
    print(f"   First 10: {[round(x, 2) for x in normal_sample[:10]]}")

    # Create the theoretical normal distribution under the null hypothesis.
    distribution_normal = NormalDistribution(mean=5, standard_deviation=2)

    # Run test KS
    print("\n▶ Running the Kolmogorov-Smirnov test...")
    normal_ks_test = KolmogorovSmirnovTest(
        sample=normal_sample,
        sample_size=len(normal_sample),
        significance_level=ALPHA,
        distribution=distribution_normal,
    )

    result_normal = normal_ks_test.run_test()

    print("\n▶ RESULT TEST KS - NORMAL:")
    print(f"   Calculated KS = {result_normal.ks_statistic:.4f}")
    print(f"   Critical KS (α={ALPHA}) = {result_normal.critical_ks:.4f}")
    print(f"   Degrees of freedom = {result_normal.degrees_of_freedom}")
    print(f"   Significance level = {result_normal.significance_level}")
    print(f"   Number of intervals = {result_normal.interval_count}")
    print(
        f"   Decision: {'Reject H₀' if result_normal.rejects_null_hypothesis else 'Do not reject H₀'}"
    )
    print(
        f"   Interpretation: The data {'do not follow' if result_normal.rejects_null_hypothesis else 'follow'} a normal distribution"
    )

    print("\n▶ Matrix of intervals:")
    print(
        f"{'Interval':>15} {'FO':>6} {'FE':>10} {'PO':>10} {'PE':>10} {'POac':>10} {'PEac':>10} {'|PEac - PEac|':>10} {'MAX':>10}"
    )
    print("-" * 110)

    n = len(normal_sample)
    for i, row in enumerate(result_normal.matrix):
        if i < len(result_normal.matrix) - 1:
            print(
                f"  [{row[0]:.2f} - {row[1]:.2f}) "
                f"{row[2]:>6.0f} {row[3]:>10.2f} "
                f"{row[4]:>10.4f} {row[5]:>10.4f} "
                f"{row[6]:>10.4f} {row[7]:>10.4f} "
                f"{row[8]:>10.4f} {row[9]:>10.4f}"
            )
        else:
            print(
                f"  [{row[0]:.2f} - {row[1]:.2f}] "
                f"{row[2]:>6.0f} {row[3]:>10.2f} "
                f"{row[4]:>10.4f} {row[5]:>10.4f} "
                f"{row[6]:>10.4f} {row[7]:>10.4f} "
                f"{row[8]:>10.4f} {row[9]:>10.4f}"
            )

    # ============================================================
    # EXAMPLE 3: EXPONENTIAL
    # ============================================================
    print("\n" + "=" * 110)
    print("EXAMPLE 3: EXPONENTIAL Exp(mean=2)")
    print("=" * 110)

    # Generate a random sample from the exponential distribution.
    print("\n▶ Generating a random sample with ExponentialGenerator...")
    gen_exponential = ExponentialGenerator(2)
    exponential_sample = gen_exponential.generate_numbers(200)
    print(f"   Generated sample: {len(exponential_sample)} values")
    print(f"   First 10: {[round(x, 2) for x in exponential_sample[:10]]}")

    # Create the theoretical exponential distribution under the null hypothesis.
    distribution_exponential = ExponentialDistribution(mean=2)

    # Run test KS
    print("\n▶ Running the Kolmogorov-Smirnov test...")
    exponential_ks_test = KolmogorovSmirnovTest(
        sample=exponential_sample,
        sample_size=len(exponential_sample),
        significance_level=ALPHA,
        distribution=distribution_exponential,
    )

    result_exponential = exponential_ks_test.run_test()

    print("\n▶ RESULT TEST KS - EXPONENTIAL:")
    print(f"   Calculated KS = {result_exponential.ks_statistic:.4f}")
    print(f"   Critical KS (α={ALPHA}) = {result_exponential.critical_ks:.4f}")
    print(f"   Degrees of freedom = {result_exponential.degrees_of_freedom}")
    print(f"   Significance level = {result_exponential.significance_level}")
    print(f"   Number of intervals = {result_exponential.interval_count}")
    print(
        f"   Decision: {'Reject H₀' if result_exponential.rejects_null_hypothesis else 'Do not reject H₀'}"
    )
    print(
        f"   Interpretation: The data {'do not follow' if result_exponential.rejects_null_hypothesis else 'follow'} an exponential distribution"
    )

    print("\n▶ Matrix of intervals:")
    print(
        f"{'Interval':>15} {'FO':>6} {'FE':>10} {'PO':>10} {'PE':>10} {'POac':>10} {'PEac':>10} {'|PEac - PEac|':>10} {'MAX':>10}"
    )
    print("-" * 110)

    n = len(exponential_sample)
    for i, row in enumerate(result_exponential.matrix):
        if i < len(result_exponential.matrix) - 1:
            print(
                f"  [{row[0]:.2f} - {row[1]:.2f}) "
                f"{row[2]:>6.0f} {row[3]:>10.2f} "
                f"{row[4]:>10.4f} {row[5]:>10.4f} "
                f"{row[6]:>10.4f} {row[7]:>10.4f} "
                f"{row[8]:>10.4f} {row[9]:>10.4f}"
            )
        else:
            print(
                f"  [{row[0]:>.2f} - {row[1]:>.2f}] "
                f"{row[2]:>6.0f} {row[3]:>10.2f} "
                f"{row[4]:>10.4f} {row[5]:>10.4f} "
                f"{row[6]:>10.4f} {row[7]:>10.4f} "
                f"{row[8]:>10.4f} {row[9]:>10.4f}"
            )
