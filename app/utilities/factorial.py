def factorial(n: float) -> float:
    """Calculate the factorial of a number, including floating-point values.

    Integer inputs use exact recursive calculation. Floating-point inputs use the
    gamma function: factorial(x) = Gamma(x + 1).

    Args:
        n: Integer or floating-point value.

    Returns:
        The factorial as a floating-point number.
    """
    import math

    # Use exact calculation for non-negative integers and near-integer values.
    if abs(n - round(n)) < 1e-10 and n >= 0:
        n_int = int(round(n))
        # Base case.
        if n_int == 0 or n_int == 1:
            return 1.0
        # Calculate recursively for integers.
        return float(n_int * factorial(n_int - 1))
    else:
        # For floating-point numbers not integers, use the function Gamma
        # factorial(x) = Gamma(x+1)
        return math.gamma(n + 1)


# Example usage.
if __name__ == "__main__":
    print(f"factorial(5) = {factorial(5)}")  # 120.0
    print(f"factorial(5.0) = {factorial(5.0)}")  # 120.0
    print(f"factorial(5.5) = {factorial(5.5)}")  # ~287.885
    print(f"factorial(3.2) = {factorial(3.2)}")  # ~7.756
    print(f"factorial(0.5) = {factorial(0.5)}")  # ~0.886 (Gamma(1.5))
