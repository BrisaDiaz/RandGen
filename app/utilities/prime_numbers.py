def is_prime(num: int) -> bool:
    """Determine whether a number is prime."""
    if num <= 1:
        return False  # Numbers less than or equal to 1 are not prime.
    if num <= 3:
        return True  # 2 and 3 are prime.
    if num % 2 == 0 or num % 3 == 0:
        return False  # Exclude multiples of 2 and 3.

    # Check factors from 5 through the square root of the number.
    i = 5
    while i * i <= num:
        if num % i == 0 or num % (i + 2) == 0:
            return False
        i += 6

    return True


def next_prime_number(start: int) -> int:
    """Find the smallest prime number greater than or equal to start."""
    if is_prime(start):
        return start

    num = start + 1
    while not is_prime(num):
        num += 1

    return num


# Example usage.
if __name__ == "__main__":
    print(f"next_prime_number(-5) = {next_prime_number(-5)}")  # 2
    print(f"next_prime_number(12) = {next_prime_number(12)}")  # 13
    print(f"next_prime_number(15) = {next_prime_number(15)}")  # 17
    print(f"next_prime_number(2) = {next_prime_number(2)}")  # 2
    print(f"next_prime_number(8) = {next_prime_number(8)}")  # 11
