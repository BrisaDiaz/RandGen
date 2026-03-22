def factorial(n: float) -> float:
    """Calcula el factorial de un número (acepta flotantes).

    Para números enteros, calcula el factorial exacto.
    Para números flotantes, utiliza la función Gamma: factorial(x) = Gamma(x+1)

    Args:
        n: Número (puede ser entero o flotante)

    Returns:
        El factorial del número (flotante para valores no enteros)
    """
    import math

    # Si es un número entero (o muy cercano a un entero), usar método exacto
    if abs(n - round(n)) < 1e-10 and n >= 0:
        n_int = int(round(n))
        # Caso base: si n es 0 o 1, devuelve 1
        if n_int == 0 or n_int == 1:
            return 1.0
        # Llamada recursiva para enteros
        return float(n_int * factorial(n_int - 1))
    else:
        # Para flotantes no enteros, usar la función Gamma
        # factorial(x) = Gamma(x+1)
        return math.gamma(n + 1)

# Ejemplos de uso
if __name__ == "__main__":
    print(f"factorial(5) = {factorial(5)}")  # 120.0
    print(f"factorial(5.0) = {factorial(5.0)}")  # 120.0
    print(f"factorial(5.5) = {factorial(5.5)}")  # ~287.885
    print(f"factorial(3.2) = {factorial(3.2)}")  # ~7.756
    print(f"factorial(0.5) = {factorial(0.5)}")  # ~0.886 (Gamma(1.5))