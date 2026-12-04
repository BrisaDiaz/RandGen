import math
from abc import ABC, abstractmethod
from typing import NamedTuple
from app.utilidades.factorial import factorial
from scipy.stats import norm
from scipy.stats import (
    norm,
    bernoulli,
    binom,
    geom,
    nbinom,
    beta as beta_dist,
    chi2,
    t as t_dist,
    f as f_dist,
    lognorm,
    weibull_min,
    gamma as gamma_dist,
    pareto,
)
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

class DistribucionBernoulli(Distribucion):
    """Distribución Bernoulli(p) con soporte {0, 1}."""

    def __init__(self, p: float):
        self.p = p

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        k = int(round(args.limite_inferior))
        prob = bernoulli.pmf(k, self.p)
        return float(prob * args.tamano_muestra)


class DistribucionBinomial(Distribucion):
    """Distribución Binomial(n, p)."""

    def __init__(self, n: int, p: float):
        self.n = n
        self.p = p

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        k = int(round(args.limite_inferior))
        prob = binom.pmf(k, self.n, self.p)
        return float(prob * args.tamano_muestra)


class DistribucionGeometrica(Distribucion):
    """Distribución Geométrica(p) en soporte {1, 2, ...} (ensayos hasta 1er éxito)."""

    def __init__(self, p: float):
        self.p = p

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        k = int(round(args.limite_inferior))
        prob = geom.pmf(k, self.p)
        return float(prob * args.tamano_muestra)


class DistribucionBinomialNegativa(Distribucion):
    """Distribución Binomial Negativa(r, p) contando fallos antes de r éxitos {0, 1, ...}."""

    def __init__(self, r: int, p: float):
        self.r = r
        self.p = p

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        k = int(round(args.limite_inferior))
        prob = nbinom.pmf(k, self.r, self.p)
        return float(prob * args.tamano_muestra)


class DistribucionBeta(Distribucion):
    """Distribución Beta(alpha, beta) en [0, 1]."""

    def __init__(self, alpha: float, beta: float):
        self.alpha = alpha
        self.beta = beta

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        p_inf = beta_dist.cdf(args.limite_inferior, self.alpha, self.beta)
        p_sup = beta_dist.cdf(args.limite_superior, self.alpha, self.beta)
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionChiCuadrado(Distribucion):
    """Distribución Chi-Cuadrado con k grados de libertad."""

    def __init__(self, k: int):
        self.k = k

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        p_inf = chi2.cdf(args.limite_inferior, df=self.k)
        p_sup = chi2.cdf(args.limite_superior, df=self.k)
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionTStudent(Distribucion):
    """Distribución t de Student con df grados de libertad."""

    def __init__(self, df: int):
        self.df = df

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        p_inf = t_dist.cdf(args.limite_inferior, df=self.df)
        p_sup = t_dist.cdf(args.limite_superior, df=self.df)
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionF(Distribucion):
    """Distribución F con df1 y df2 grados de libertad."""

    def __init__(self, df1: int, df2: int):
        self.df1 = df1
        self.df2 = df2

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        p_inf = f_dist.cdf(args.limite_inferior, dfn=self.df1, dfd=self.df2)
        p_sup = f_dist.cdf(args.limite_superior, dfn=self.df1, dfd=self.df2)
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionLogNormal(Distribucion):
    """Distribución Log-Normal con parámetros mu y sigma del logaritmo."""

    def __init__(self, mu: float, sigma: float):
        self.mu = mu
        self.sigma = sigma

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        # En scipy.stats.lognorm, scale = exp(mu) y s = sigma
        p_inf = lognorm.cdf(args.limite_inferior, s=self.sigma, scale=math.exp(self.mu))
        p_sup = lognorm.cdf(args.limite_superior, s=self.sigma, scale=math.exp(self.mu))
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionWeibull(Distribucion):
    """Distribución de Weibull con parámetro de forma c y escala."""

    def __init__(self, forma: float, escala: float):
        self.forma = forma
        self.escala = escala

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        p_inf = weibull_min.cdf(args.limite_inferior, c=self.forma, scale=self.escala)
        p_sup = weibull_min.cdf(args.limite_superior, c=self.forma, scale=self.escala)
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionGamma(Distribucion):
    """Distribución Gamma con forma (k) y escala (theta)."""

    def __init__(self, shape: float, scale: float):
        self.shape = shape
        self.scale = scale

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        p_inf = gamma_dist.cdf(args.limite_inferior, a=self.shape, scale=self.scale)
        p_sup = gamma_dist.cdf(args.limite_superior, a=self.shape, scale=self.scale)
        return float((p_sup - p_inf) * args.tamano_muestra)


class DistribucionPareto(Distribucion):
    """Distribución de Pareto con escala (x_m) y forma (alpha)."""

    def __init__(self, escala: float, forma: float):
        self.escala = escala
        self.forma = forma

    def calcular_frecuencia_esperada(self, args: ArgumentoCalculoFrecuenciaEsperada) -> float:
        # En scipy.stats.pareto, b = forma y scale = escala (soporte x >= scale)
        p_inf = pareto.cdf(args.limite_inferior, b=self.forma, scale=self.escala)
        p_sup = pareto.cdf(args.limite_superior, b=self.forma, scale=self.escala)
        return float((p_sup - p_inf) * args.tamano_muestra)
    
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
    