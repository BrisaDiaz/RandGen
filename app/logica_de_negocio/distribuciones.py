import math
from abc import ABC, abstractmethod
from typing import NamedTuple
from app.utilidades.factorial import factorial
from scipy.stats import norm

class ArgumentoCalculoFrecuenciaEsperada(NamedTuple):
    """Argumentos para el cálculo de frecuencia esperada."""
    cant_intervalos: int
    tamano_muestra: int
    limite_inferior: float
    limite_superior: float


class Distribucion(ABC):
    """Clase base abstracta para distribuciones."""

    @abstractmethod
    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        """Calcula la frecuencia esperada para la distribución.

        Args:
            args: Argumentos para el cálculo

        Returns:
            Frecuencia esperada como número float
        """
        pass


class DistribucionUniforme(Distribucion):
    """Distribución uniforme."""

    def __init__(self, a: float, b: float):
        self.a = a
        self.b = b

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        """Para una distribución uniforme, la frecuencia esperada en cada intervalo es igual."""
        # FE = tamano_muestra / cant_intervalos
        return args.tamano_muestra / args.cant_intervalos


class DistribucionExponencial(Distribucion):
    """Distribución exponencial."""

    def __init__(self, media: float):
        self.media = media  # media = 1/lambda

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        """Calcula la frecuencia esperada para distribución exponencial."""
        # lambda = 1/media
        # P(X <= limite_inferior) = 1 - e^(-limite_inferior / media)
        probabilidad_limite_inferior = 1 - math.exp(-args.limite_inferior / self.media)
        # P(X <= limite_superior) = 1 - e^(-limite_superior / media)
        probabilidad_limite_superior = 1 - math.exp(-args.limite_superior / self.media)

        # FE = P(limite_inferior < X <= limite_superior) * tamano_muestra
        return (probabilidad_limite_superior - probabilidad_limite_inferior) * args.tamano_muestra


class DistribucionPoisson(Distribucion):
    """Distribución de Poisson."""

    def __init__(self, media: float):
        self.media = media  # lambda

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        """Calcula la frecuencia esperada para distribución de Poisson."""
        # Para una distribución de Poisson, cada valor entero representa un intervalo discreto.
        # Por lo tanto, se calcula la frecuencia esperada para el valor entero correspondiente al límite inferior del intervalo.
        valor_unico = args.limite_inferior

        # lambda = media
        # P(X = valor_unico) = (lambda^valor_unico * e^(-lambda)) / valor_unico!
        probabilidad = (math.pow(self.media, valor_unico) *
                        math.exp(-self.media)) / factorial(valor_unico)

        # FE = P(X = valor_unico) * tamano_muestra
        return probabilidad * args.tamano_muestra


class DistribucionNormal(Distribucion):
    """Distribución normal."""

    def __init__(self, media: float, desviacion_estandar: float):
        self.media = media
        self.desviacion_estandar = desviacion_estandar

    def calcular_frecuencia_esperada_v1(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        """Calcula la frecuencia esperada para distribución normal utilizando la marca de clase."""
        marca_clase = (args.limite_inferior + args.limite_superior) / 2

        # P(X = marca_clase) = (1 / (desviacion_estandar * sqrt(2 * pi))) *
        #                      e^(-0.5 * ((marca_clase - media) / desviacion_estandar)^2)
        probabilidad = (1 / (self.desviacion_estandar * math.sqrt(2 * math.pi)) *
                        math.exp(-0.5 * ((marca_clase - self.media) / self.desviacion_estandar) ** 2))

        # FE = P(X = marca_clase) * tamano_muestra
        return probabilidad * args.tamano_muestra

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        """Calcula la frecuencia esperada para distribución normal."""

        # P(X = limite_inferior)
        a = norm.cdf(args.limite_inferior, loc=self.media, scale=self.desviacion_estandar)

        # P(X = limite_superior)
        b = norm.cdf(args.limite_superior, loc=self.media, scale=self.desviacion_estandar)

        # Probabilidad del rango
        probabilidad =  b - a

        # FE = P(X = marca_clase) * tamano_muestra
        return probabilidad * args.tamano_muestra


# Ejemplo de uso
if __name__ == "__main__":
    # Crear argumentos de ejemplo
    args = ArgumentoCalculoFrecuenciaEsperada(
        cant_intervalos=13,
        tamano_muestra=150,
        limite_inferior=10,
        limite_superior=20
    )

    media = 5
    dev = 2

    # Probar distribuciones
    uniforme = DistribucionUniforme(10, 50)
    print(f"Uniforme FE: {uniforme.calcular_frecuencia_esperada(args)}")

    exponencial = DistribucionExponencial(media=media)
    print(f"Exponencial FE: {exponencial.calcular_frecuencia_esperada(args)}")

    poisson = DistribucionPoisson(media=media)
    print(f"Poisson FE: {poisson.calcular_frecuencia_esperada(args)}")

    normal = DistribucionNormal(media=media, desviacion_estandar=dev)
    print(f"Normal FE: {normal.calcular_frecuencia_esperada(args)}")