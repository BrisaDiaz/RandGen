import math

from scipy.stats import chi2

from app.business_logic.distributions import Distribution, ExpectedFrequencyArguments
from app.utilities.prime_numbers import next_prime_number


class ChiSquareTestResult:
    """Result of the test of chi-square."""

    def __init__(
        self,
        chi_square_statistic: float,
        critical_chi_square: float,
        degrees_of_freedom: int,
        significance_level: float,
        interval_count: int,
        sample_size: int,
        matrix: list[list[float]],
        rejects_null_hypothesis: bool,
    ) -> None:
        self.chi_square_statistic = chi_square_statistic
        self.critical_chi_square = critical_chi_square
        self.degrees_of_freedom = degrees_of_freedom
        self.significance_level = significance_level
        self.interval_count = interval_count
        self.matrix = matrix
        self.rejects_null_hypothesis = rejects_null_hypothesis
        self.sample_size = sample_size

    def __repr__(self) -> str:
        return (
            f"ChiSquareTestResult("
            f"χ²_calc={self.chi_square_statistic:.4f}, "
            f"χ²_crit={self.critical_chi_square:.4f}, "
            f"degrees_of_freedom={self.degrees_of_freedom}, "
            f"α={self.significance_level}, "
            f"intervals={self.interval_count}, "
            f"sample_size={self.sample_size}, "
            f"rejects_null_hypothesis={self.rejects_null_hypothesis})"
        )


class ChiSquareTest:
    """Class for run the test of goodness of fit chi-square."""

    def __init__(
        self,
        sample: list[float],
        distribution: Distribution,
        estimated_parameter_count: int,
        significance_level: float,
    ) -> None:
        """
        Args:
            sample: Numbers to analyze.
            distribution: The theoretical distribution under the null hypothesis.
            estimated_parameter_count: Number of estimated parameters (m).
            significance_level: Level of significance (alpha)
        """
        self.sample = sample
        self.sample_size = len(sample)  # N
        self.distribution = distribution
        self.estimated_parameter_count = estimated_parameter_count  # m
        self.significance_level = significance_level  # alpha

        # By default is calculated a sample_size of intervals for a distribution continuous.
        # For discrete distributions, the interval count is recalculated in _calculate_discrete_matrix.
        self.interval_count = next_prime_number(round(math.sqrt(self.sample_size)))  # k
        self.degrees_of_freedom = (
            self.interval_count - 1 - estimated_parameter_count
        )  # v = k - 1 - m

        self.matrix: list[
            list[float]
        ] = []  # [lower_bound, upper_bound, observed, expected, (FO - FE)^2 / FE, cumulative]
        self.chi_square_statistic: float = 0.0
        self.critical_chi_square: float = 0.0

    def _calculate_discrete_matrix(self) -> None:
        """Create one interval for each unique value in a discrete sample."""
        matrix: list[list[float]] = []
        values = sorted(set(self.sample))

        for value in values:
            # [value, value, observed, expected, (FO-FE)^2/FE, cumulative]
            matrix.append([float(value), float(value), 0.0, 0.0, 0.0, 0.0])

        self.interval_count = len(matrix)
        self.degrees_of_freedom = self.interval_count - 1 - self.estimated_parameter_count
        self.matrix = matrix

    def _calculate_continuous_matrix(self) -> None:
        """Create equal-width intervals for a continuous distribution."""
        matrix: list[list[float]] = []
        min_sample = min(self.sample)
        max_sample = max(self.sample)
        interval_width = (max_sample - min_sample) / self.interval_count

        for i in range(self.interval_count):
            lower_bound = min_sample + i * interval_width
            upper_bound = lower_bound + interval_width
            # [lower_bound, upper_bound, observed, expected, (FO-FE)^2/FE, cumulative]
            matrix.append([lower_bound, upper_bound, 0.0, 0.0, 0.0, 0.0])

        self.matrix = matrix

    def _calculate_frequencies(self, is_distribution_discrete: bool = False) -> None:
        """Calculate observed and expected frequencies."""
        # Calculate frequency observed (FO)
        for number in self.sample:
            for row in self.matrix:
                lower_bound, upper_bound = row[0], row[1]

                if is_distribution_discrete:
                    # In a discrete distribution, each interval represents one unique value.
                    if number == lower_bound:
                        row[2] += 1
                        break
                else:
                    # The upper bound is exclusive.
                    if lower_bound <= number < upper_bound:
                        row[2] += 1  # Increment frequency observed
                        break

        # Calculate frequency expected (FE)
        for row in self.matrix:
            lower_bound, upper_bound = row[0], row[1]

            # Build the expected-frequency calculation arguments.
            args = ExpectedFrequencyArguments(
                interval_count=self.interval_count,
                sample_size=self.sample_size,
                lower_bound=lower_bound,
                upper_bound=upper_bound,
            )

            fe = self.distribution.calculate_expected_frequency(args)
            row[3] = fe  # Save frequency expected

        # Calculate intervals with frequency expected < 5
        i = 0
        while i < len(self.matrix):
            if self.matrix[i][3] < 5:
                self._combine_intervals(i, is_distribution_discrete)
                # Do not increment i because the indices changed.
            else:
                i += 1

        # If is distribution discrete, adjust the FE of the last interval
        if is_distribution_discrete and self.matrix:
            expected_frequency_sum = sum(row[3] for row in self.matrix)
            last_row = self.matrix[-1]
            # Make the total expected frequency equal the sample size.
            last_row[3] = self.sample_size - (expected_frequency_sum - last_row[3])

    def _calculate_statistics(self) -> None:
        """Calculate the chi-square statistic and cumulative values."""
        cumulative_chi_square = 0.0
        for row in self.matrix:
            fe = row[3]
            if fe > 0:
                statistic = (row[2] - fe) ** 2 / fe
                row[4] = statistic
                cumulative_chi_square += statistic
                row[5] = cumulative_chi_square
            else:
                row[4] = 0.0
                row[5] = cumulative_chi_square

        # The test statistic is the cumulative value for the last interval.
        if self.matrix:
            self.chi_square_statistic = self.matrix[-1][5]

    def _combine_intervals(self, index: int, is_distribution_discrete: bool = False) -> None:
        """Combine an interval with the next one when its expected frequency is below 5."""
        if index >= len(self.matrix) - 1:
            # Combine the last interval with the previous one.
            index = len(self.matrix) - 2
            if index < 0:
                return

        current = self.matrix[index]
        following = self.matrix[index + 1]

        # For discrete distributions, the bounds are specific values.
        if is_distribution_discrete:
            # Extend the current interval to include the next value.
            current[1] = following[1]
        else:
            current[1] = following[1]

        current[2] += following[2]
        current[3] += following[3]

        # Statistics are recalculated after interval merging.
        current[4] = 0.0
        current[5] = 0.0

        self.matrix.pop(index + 1)

        self.interval_count = len(self.matrix)
        self.degrees_of_freedom = self.interval_count - 1 - self.estimated_parameter_count

        if current[3] < 5:
            self._combine_intervals(index, is_distribution_discrete)

    def calculate_critical_chi_square(self) -> None:
        """Calculated the value critical of chi-square using scipy.stats."""
        if self.degrees_of_freedom > 0:
            self.critical_chi_square = chi2.ppf(
                1 - self.significance_level, self.degrees_of_freedom
            )
        else:
            self.critical_chi_square = float(
                "inf"
            )  # The null hypothesis cannot be rejected when degrees of freedom are non-positive.

    def run_test(self, is_distribution_discrete: bool) -> ChiSquareTestResult:
        """
        Run the complete chi-square goodness-of-fit test.

        Args:
            is_distribution_discrete: Whether the distribution is discrete.

        Returns:
            The test result and its interval matrix.
        """
        # Create the matrix according to the distribution type.
        if is_distribution_discrete:
            self._calculate_discrete_matrix()
        else:
            self._calculate_continuous_matrix()

        # Calculate frequencies.
        self._calculate_frequencies(is_distribution_discrete)

        # Calculate statistics.
        self._calculate_statistics()

        # Calculate the critical value.
        self.calculate_critical_chi_square()

        # Reject the null hypothesis when the statistic exceeds the critical value.
        rejects_null_hypothesis = self.chi_square_statistic > self.critical_chi_square

        return ChiSquareTestResult(
            chi_square_statistic=self.chi_square_statistic,
            critical_chi_square=self.critical_chi_square,
            degrees_of_freedom=self.degrees_of_freedom,
            significance_level=self.significance_level,
            interval_count=self.interval_count,
            matrix=self.matrix,
            rejects_null_hypothesis=rejects_null_hypothesis,
            sample_size=self.sample_size,
        )


# Example usage.
if __name__ == "__main__":
    import random

    from app.business_logic.distributions import PoissonDistribution, UniformDistribution
    from app.business_logic.random_generators import PoissonGenerator, UniformGenerator

    # Set a seed for reproducibility.
    random.seed(42)

    # ============================================================
    # EXAMPLE 1: DISTRIBUTION CONTINUOUS - UNIFORM
    # ============================================================
    print("\n" + "=" * 70)
    print("EXAMPLE 1: DISTRIBUTION CONTINUOUS - UNIFORM U(0, 10)")
    print("=" * 70)

    # Generate a random sample from the uniform distribution.
    print("\n▶ Generating a random sample with UniformGenerator...")
    gen_uniform = UniformGenerator(0, 10)
    uniform_sample = gen_uniform.generate_numbers(200)
    print(f"   Generated sample: {len(uniform_sample)} values")
    print(f"   First 10: {[round(x, 2) for x in uniform_sample[:10]]}")

    # Create the theoretical uniform distribution under the null hypothesis.
    distribution_uniform = UniformDistribution(a=0, b=10)

    # Run test
    print("\n▶ Running the chi-square test...")
    uniform_test = ChiSquareTest(
        sample=uniform_sample,
        distribution=distribution_uniform,
        estimated_parameter_count=0,
        significance_level=0.05,
    )

    result_uniform = uniform_test.run_test(is_distribution_discrete=False)

    print("\n▶ RESULT TEST UNIFORM:")
    print(f"   Calculated χ² = {result_uniform.chi_square_statistic:.4f}")
    print(f"   Critical χ² = {result_uniform.critical_chi_square:.4f}")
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
    print(f"{'   Interval':>10} {'FO':>8} {'FE':>8} {'(FO-FE)^2/FE':>15} {'Cumulative':>10}")
    print("-" * 70)
    for i, row in enumerate(result_uniform.matrix):
        if i < len(result_uniform.matrix) - 1:
            # Intermediate intervals: [lower, upper).
            print(
                f"   [{row[0]:>.2f} - {row[1]:>.2f})  {row[2]:>8.0f} {row[3]:>8.2f} {row[4]:>15.4f} {row[5]:>8.4f}"
            )
        else:
            # Last interval: [lower, upper] (inclusive).
            print(
                f"   [{row[0]:>.2f} - {row[1]:>.2f}]  {row[2]:>8.0f} {row[3]:>8.2f} {row[4]:>15.4f} {row[5]:>8.4f}"
            )

    # ============================================================
    # EXAMPLE 2: DISTRIBUTION DISCRETE - POISSON
    # ============================================================
    print("\n" + "=" * 70)
    print("EXAMPLE 2: DISTRIBUTION DISCRETE - POISSON P(λ=3)")
    print("=" * 70)

    # Generate a random sample from the Poisson distribution.
    print("\n▶ Generating a random sample with PoissonGenerator...")
    gen_poisson = PoissonGenerator(3)
    sample_poisson = gen_poisson.generate_numbers(150)
    print(f"   Generated sample: {len(sample_poisson)} values")
    print(f"   First 10: {sample_poisson[:10]}")
    print(f"   Unique values: {sorted(set(sample_poisson))}")

    # Create the theoretical Poisson distribution under the null hypothesis.
    distribution_poisson = PoissonDistribution(mean=3)

    # Run test
    print("\n▶ Running the chi-square test...")
    poisson_test = ChiSquareTest(
        sample=sample_poisson,
        distribution=distribution_poisson,
        estimated_parameter_count=0,
        significance_level=0.05,
    )

    result_poisson = poisson_test.run_test(is_distribution_discrete=True)

    print("\n▶ RESULT TEST POISSON:")
    print(f"   Calculated χ² = {result_poisson.chi_square_statistic:.4f}")
    print(f"   Critical χ² = {result_poisson.critical_chi_square:.4f}")
    print(f"   Degrees of freedom = {result_poisson.degrees_of_freedom}")
    print(f"   Significance level = {result_poisson.significance_level}")
    print(f"   Number of intervals = {result_poisson.interval_count}")
    print(
        f"   Decision: {'Reject H₀' if result_poisson.rejects_null_hypothesis else 'Do not reject H₀'}"
    )
    print(
        f"   Interpretation: The data {'do not follow' if result_poisson.rejects_null_hypothesis else 'follow'} a Poisson distribution"
    )

    print("\n▶ Matrix of intervals (discrete values):")
    print(f"{'   Interval':>10} {'FO':>8} {'FE':>8} {'(FO-FE)^2/FE':>15} {'Cumulative':>10}")
    print("-" * 70)
    for row in result_poisson.matrix:
        if row[0] == row[1]:
            # Unique value.
            print(
                f"   {row[0]:>3.0f}      {row[2]:>8.0f} {row[3]:>8.2f} {row[4]:>15.4f} {row[5]:>8.4f}"
            )
        else:
            # Range of values (after combining).
            print(
                f"   [{row[0]:.0f} - {row[1]:.0f}]   {row[2]:>7.0f} {row[3]:>8.2f} {row[4]:>15.4f} {row[5]:>8.4f}"
            )
