import math
import random
from abc import ABC, abstractmethod
from typing import List, Union, Tuple, Optional


def get_rnd(decimales: Optional[int] = 16) -> float:
    """Genera un número aleatorio en el intervalo [0, 1)"""
    return round(random.random(), 16)


def generar_numeros(
        generador: 'GeneradorVariablesAleatorias',
        cantidad_total: int,
        decimales: Optional[int] = 16
) -> List[float | int]:
    """Función para generar una cantidad específica de números aleatorios
    utilizando un generador de distribución.
    
    Args:
        generador: Instancia del generador de distribución
        cantidad_total: Cantidad de números a generar
        decimales: Número de decimales para los números generados
    
    Returns:
        List[float]: Lista de números generados
    """

    numeros: List[float | int] = []

    for _ in range(cantidad_total):
        numero = generador.generar_numero()
        if isinstance(numero, (int, float)):
            numeros.append(round(numero, decimales) if isinstance(numero, float) else numero)

    return numeros


def generar_numeros_de_a_pares(
        generador: 'GeneradorVariablesAleatorias',
        cantidad_total: int,
        decimales: Optional[int] = 16
) -> List[float]:
    """Genera números de a pares cuando el generador devuelve tuplas.
    
    Args:
        generador: Instancia del generador de distribución
        cantidad_total: Cantidad de números a generar
        decimales: Número de decimales para los números generados
    
    Returns:
        List[float]: Lista de números generados
    """

    numeros: List[float] = []
    contador_numeros = 0

    # Generamos números de a pares mientras sea posible
    for _ in range(cantidad_total // 2):
        resultado = generador.generar_numero()

        if isinstance(resultado, tuple) and len(resultado) == 2:
            numero1, numero2 = resultado
            numeros.extend([round(numero1, decimales) if isinstance(numero1, float) else numero1, 
            round(numero2, decimales) if isinstance(numero2, float) else numero2])
            contador_numeros += 2

    # Si la cantidad total es impar, el último número se genera por separado
    if contador_numeros < cantidad_total:
        resultado = generador.generar_numero()

        if isinstance(resultado, tuple):
            numeros.append(resultado[0])  # Solo se toma el primer número

    return numeros


class GeneradorVariablesAleatorias(ABC):
    """Clase abstracta base para los generadores de distribuciones."""

    @abstractmethod
    def generar_numero(self) -> Union[float, Tuple[float, float]]:
        """Método abstracto para generar un número aleatorio
        según la distribución específica.

        Returns:
            Union[float, Tuple[float, float]]: Número o par de números generados
        """
        pass

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[float]:
        """Método para generar una cantidad específica de números aleatorios.
        
        Args:
            cantidad: Cantidad de números a generar
            decimales: Número de decimales (0-16). Si es None, usa máxima precisión.
        
        Returns:
            List[float]: Lista de números generados
        """
        return generar_numeros(self, cantidad, decimales)


class GeneradorUniforme(GeneradorVariablesAleatorias):
    """Clase para generar números aleatorios con distribución uniforme."""

    def __init__(self, a: float, b: float):
        self.a = a
        self.b = b

    def generar_numero(self) -> float:
        rnd = get_rnd()
        return self.a + rnd * (self.b - self.a)

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[float]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorExponencial(GeneradorVariablesAleatorias):
    """Clase para generar números aleatorios con distribución exponencial."""

    def __init__(self, media: float):
        self.media = media  # media = 1/lambda

    def generar_numero(self) -> float:
        rnd = get_rnd()
        return -self.media * math.log(1 - rnd)

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[float]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorPoisson(GeneradorVariablesAleatorias):
    """Clase para generar números aleatorios con distribución de Poisson."""

    def __init__(self, media: float):
        self.media = media

    def generar_numero(self) -> int:
        p = 1.0
        x = -1
        a = math.exp(-self.media)

        while True:
            u = get_rnd()
            p = p * u
            x = x + 1
            if p < a:
                break

        return int(x)

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[int]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorNormal(GeneradorVariablesAleatorias):
    """Clase para generar números aleatorios con distribución normal."""

    def __init__(self, media: float, desviacion: float):
        self.media = media
        self.desviacion = desviacion

    def generar_numero(self) -> Tuple[float, float]:
        rnd1 = get_rnd()
        rnd2 = get_rnd()

        a = math.sqrt(-2 * math.log(1 - rnd1))
        b = 2 * math.pi * rnd2

        z1 = a * math.cos(b)
        z2 = a * math.sin(b)

        n1 = self.media + self.desviacion * z1
        n2 = self.media + self.desviacion * z2

        return (n1, n2)

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[float]:
        return generar_numeros_de_a_pares(self, cantidad, decimales)