def es_primo(num: int) -> bool:
    """Determina si un número es primo."""
    if num <= 1:
        return False  # Los números menores o iguales a 1 no son primos
    if num <= 3:
        return True  # 2 y 3 son primos
    if num % 2 == 0 or num % 3 == 0:
        return False  # Eliminar múltiplos de 2 y 3

    # Verificar factores desde 5 hasta la raíz cuadrada de num
    i = 5
    while i * i <= num:
        if num % i == 0 or num % (i + 2) == 0:
            return False
        i += 6

    return True


def siguiente_numero_primo(inicio: int) -> int:
    """Encuentra el siguiente número primo a partir de un número dado."""
    if es_primo(inicio):
        return inicio

    num = inicio + 1
    while not es_primo(num):
        num += 1

    return num


# Ejemplos de uso
if __name__ == "__main__":
    print(f"factorial(5) = {siguiente_numero_primo(-5)}")  # 2
    print(f"factorial(5.0) = {siguiente_numero_primo(12)}")  # 13
    print(f"factorial(5.5) = {siguiente_numero_primo(15)}")  # 17
    print(f"factorial(3.2) = {siguiente_numero_primo(2)}")  # 2
    print(f"factorial(0.5) = {siguiente_numero_primo(8)}")  # 11