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

class GeneradorBernoulli(GeneradorVariablesAleatorias):
    """Distribución Bernoulli: Éxito (1) con probabilidad p, Fracaso (0) con 1-p."""

    def __init__(self, p: float):
        if not (0 <= p <= 1):
            raise ValueError("p debe estar entre 0 y 1")
        self.p = p

    def generar_numero(self) -> int:
        return 1 if get_rnd() < self.p else 0

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[int]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorBinomial(GeneradorVariablesAleatorias):
    """Distribución Binomial: Número de éxitos en n ensayos Bernoulli."""

    def __init__(self, n: int, p: float):
        if n < 0:
            raise ValueError("n debe ser mayor o igual a 0")
        if not (0 <= p <= 1):
            raise ValueError("p debe estar entre 0 y 1")
        self.n = n
        self.p = p

    def generar_numero(self) -> int:
        exitos = 0
        for _ in range(self.n):
            if get_rnd() < self.p:
                exitos += 1
        return exitos

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[int]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorGeometrica(GeneradorVariablesAleatorias):
    """Distribución Geométrica: Número de ensayos hasta el primer éxito."""

    def __init__(self, p: float):
        if not (0 < p <= 1):
            raise ValueError("p debe estar en (0, 1]")
        self.p = p
        self.log_q = math.log(1 - p) if p < 1 else float("-inf")

    def generar_numero(self) -> int:
        if self.p == 1:
            return 1
        u = min(max(get_rnd(), 1e-12), 1 - 1e-12)
        return math.ceil(math.log(u) / self.log_q)

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[int]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorBinomialNegativa(GeneradorVariablesAleatorias):
    """Distribución Binomial Negativa: Número de fallos antes de r éxitos."""

    def __init__(self, r: int, p: float):
        if r <= 0:
            raise ValueError("r debe ser mayor que 0")
        if not (0 < p <= 1):
            raise ValueError("p debe estar en (0, 1]")
        self.r = r
        self.p = p
        self.log_q = math.log(1 - p) if p < 1 else None

    def generar_numero(self) -> int:
        if self.p == 1:
            return 0
        fallos = 0
        for _ in range(self.r):
            u = min(max(get_rnd(), 1e-12), 1 - 1e-12)
            fallos += math.ceil(math.log(u) / self.log_q) - 1
        return fallos

    def generar_numeros(self, cantidad: int, decimales: Optional[int] = 16) -> List[int]:
        return generar_numeros(self, cantidad, decimales)


class GeneradorGamma(GeneradorVariablesAleatorias):
    """Distribución Gamma (shape k, scale theta)."""

    def __init__(self, shape: float, scale: float):
        if shape <= 0 or scale <= 0:
            raise ValueError("shape y scale deben ser mayores que 0")
        self.shape = shape
        self.scale = scale

    def generar_numero(self) -> float:
        if float(self.shape).is_integer():
            k = int(self.shape)
            prod = 1.0
            for _ in range(k):
                u = min(get_rnd(), 1 - 1e-12)
                prod *= (1 - u)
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
                if u < 1 - 0.0331 * (z ** 4) or math.log(u) < 0.5 * z ** 2 + d - d * v + d * math.log(v):
                    return self.scale * d * v


class GeneradorBeta(GeneradorVariablesAleatorias):
    """Distribución Beta(alpha, beta) mediante relación con Gamma."""

    def __init__(self, alpha: float, beta: float):
        if alpha <= 0 or beta <= 0:
            raise ValueError("alpha y beta deben ser mayores que 0")
        self.alpha = alpha
        self.beta = beta
        self._gamma_a = GeneradorGamma(shape=alpha, scale=1.0)
        self._gamma_b = GeneradorGamma(shape=beta, scale=1.0)

    def generar_numero(self) -> float:
        x = self._gamma_a.generar_numero()
        y = self._gamma_b.generar_numero()
        return x / (x + y)


class GeneradorChiCuadrado(GeneradorVariablesAleatorias):
    """Distribución Chi-Cuadrado con k grados de libertad."""

    def __init__(self, k: int):
        if k <= 0:
            raise ValueError("k debe ser mayor que 0")
        self.k = k

    def generar_numero(self) -> float:
        suma = 0.0
        for _ in range(self.k):
            u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
            u2 = get_rnd()
            z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
            suma += z ** 2
        return suma


class GeneradorTStudent(GeneradorVariablesAleatorias):
    """Distribución t de Student con df grados de libertad."""

    def __init__(self, df: int):
        if df <= 0:
            raise ValueError("df debe ser mayor que 0")
        self.df = df
        self._chi2 = GeneradorChiCuadrado(k=df)

    def generar_numero(self) -> float:
        u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
        u2 = get_rnd()
        z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
        v = self._chi2.generar_numero()
        return z / math.sqrt(v / self.df)


class GeneradorF(GeneradorVariablesAleatorias):
    """Distribución F de Fisher-Snedecor con df1 y df2 grados de libertad."""

    def __init__(self, df1: int, df2: int):
        if df1 <= 0 or df2 <= 0:
            raise ValueError("df1 y df2 deben ser mayores que 0")
        self.df1 = df1
        self.df2 = df2
        self._chi2_1 = GeneradorChiCuadrado(k=df1)
        self._chi2_2 = GeneradorChiCuadrado(k=df2)

    def generar_numero(self) -> float:
        c1 = self._chi2_1.generar_numero()
        c2 = self._chi2_2.generar_numero()
        return (c1 / self.df1) / (c2 / self.df2)


class GeneradorLogNormal(GeneradorVariablesAleatorias):
    """Distribución Log-Normal(mu, sigma)."""

    def __init__(self, mu: float, sigma: float):
        if sigma <= 0:
            raise ValueError("sigma debe ser mayor que 0")
        self.mu = mu
        self.sigma = sigma

    def generar_numero(self) -> float:
        u1 = min(max(get_rnd(), 1e-12), 1 - 1e-12)
        u2 = get_rnd()
        z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
        return math.exp(self.mu + self.sigma * z)


class GeneradorWeibull(GeneradorVariablesAleatorias):
    """Distribución de Weibull(forma, escala)."""

    def __init__(self, forma: float, escala: float):
        if forma <= 0 or escala <= 0:
            raise ValueError("forma y escala deben ser mayores que 0")
        self.forma = forma
        self.escala = escala

    def generar_numero(self) -> float:
        u = min(get_rnd(), 1 - 1e-12)
        return self.escala * ((-math.log(1 - u)) ** (1 / self.forma))


class GeneradorPareto(GeneradorVariablesAleatorias):
    """Distribución de Pareto(escala, forma)."""

    def __init__(self, escala: float, forma: float):
        if escala <= 0 or forma <= 0:
            raise ValueError("escala y forma deben ser mayores que 0")
        self.escala = escala
        self.forma = forma

    def generar_numero(self) -> float:
        u = min(get_rnd(), 1 - 1e-12)
        return self.escala / ((1 - u) ** (1 / self.forma))