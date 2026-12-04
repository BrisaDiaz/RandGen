from typing import NamedTuple

from app.logica_de_negocio.distribuciones import (
    DistribucionBernoulli,
    DistribucionBeta,
    DistribucionBinomial,
    DistribucionBinomialNegativa,
    DistribucionChiCuadrado,
    DistribucionExponencial,
    DistribucionF,
    DistribucionGamma,
    DistribucionGeometrica,
    DistribucionLogNormal,
    DistribucionNormal,
    DistribucionPareto,
    DistribucionPoisson,
    DistribucionTStudent,
    DistribucionUniforme,
    DistribucionWeibull,
)
from app.logica_de_negocio.generadores_aleatorios import (
    GeneradorBernoulli,
    GeneradorBeta,
    GeneradorBinomial,
    GeneradorBinomialNegativa,
    GeneradorChiCuadrado,
    GeneradorExponencial,
    GeneradorF,
    GeneradorGamma,
    GeneradorGeometrica,
    GeneradorLogNormal,
    GeneradorNormal,
    GeneradorPareto,
    GeneradorPoisson,
    GeneradorTStudent,
    GeneradorUniforme,
    GeneradorWeibull,
)
from app.logica_de_negocio.pruebas_vondad_de_ajuste.prueba_chi_cuadrado import PruebaChiCuadrado
from app.logica_de_negocio.pruebas_vondad_de_ajuste.prueba_ks import PruebaKS


class Argumentos(NamedTuple):
    """Argumentos para la generación de variables aleatorias."""
    distribucion: str
    nivel_de_significancia: float
    decimales_truncar: int
    cantidad_de_valores: int
    parametros: dict


MIN_CANTIDAD = 1
MAX_CANTIDAD = 1000000
MAX_DECIMALES = 16

DISTRIBUCIONES_DISCRETAS = {
    'poisson',
    'bernoulli',
    'binomial',
    'geometrica',
    'binomial_negativa',
}


def generar_variables_aleatorias_con_pruebas(
    args: Argumentos
) -> dict:
    if args.cantidad_de_valores < MIN_CANTIDAD or args.cantidad_de_valores > MAX_CANTIDAD:
        raise ValueError(f'La cantidad de valores debe estar entre {MIN_CANTIDAD} y {MAX_CANTIDAD}.')

    if args.decimales_truncar < 0 or args.decimales_truncar > MAX_DECIMALES:
        raise ValueError(f'La cantidad de decimales a truncar debe estar entre 0 y {MAX_DECIMALES}.')

    numeros = []
    distribution = None
    nombre_distribucion = ""
    es_serie_discreta = args.distribucion in DISTRIBUCIONES_DISCRETAS
    cantidad_datos_empiricos = 0
    decimales_gen = None if es_serie_discreta else args.decimales_truncar

    if args.distribucion == 'uniforme':
        a = args.parametros.get('a')
        b = args.parametros.get('b')
        if a is None or b is None:
            raise ValueError("Parámetros 'a' y 'b' son requeridos para la distribución uniforme.")
        if a >= b:
            raise ValueError(f"Parámetros inválidos para distribución uniforme: a ({a}) debe ser menor que b ({b}).")

        generador = GeneradorUniforme(a, b)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionUniforme(a, b)
        nombre_distribucion = f"Uniforme U({a:.2f}, {b:.2f})"

    elif args.distribucion == 'normal':
        media = args.parametros.get('media')
        desviacion_estandar = args.parametros.get('desviacion_estandar')
        if media is None or desviacion_estandar is None:
            raise ValueError("Parámetros 'media' y 'desviacion_estandar' son requeridos para la distribución normal.")
        if desviacion_estandar <= 0:
            raise ValueError(f"Parámetro inválido para distribución normal: desviacion_estandar ({desviacion_estandar}) debe ser mayor que 0.")

        generador = GeneradorNormal(media, desviacion_estandar)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionNormal(media, desviacion_estandar)
        nombre_distribucion = f"Normal N({media:.2f}, {desviacion_estandar:.2f})"

    elif args.distribucion == 'poisson':
        media = args.parametros.get('media')
        if media is None:
            raise ValueError("Parámetro 'media' es requerido para la distribución de Poisson.")
        if media <= 0:
            raise ValueError(f"Parámetro inválido para distribución de Poisson: media ({media}) debe ser mayor que 0.")

        generador = GeneradorPoisson(media)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionPoisson(media)
        nombre_distribucion = f"de Poisson P({media:.2f})"

    elif args.distribucion == 'exponencial':
        media = args.parametros.get('media')
        if media is None:
            raise ValueError("Parámetro 'media' es requerido para la distribución exponencial.")
        if media <= 0:
            raise ValueError(f"Parámetro inválido para distribución exponencial: media ({media}) debe ser mayor que 0.")

        generador = GeneradorExponencial(media)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionExponencial(media)
        nombre_distribucion = f"Exponencial E({media:.2f})"

    elif args.distribucion == 'bernoulli':
        p = args.parametros.get('p')
        if p is None:
            raise ValueError("Parámetro 'p' es requerido para la distribución de Bernoulli.")
        if not (0 <= p <= 1):
            raise ValueError(f"Parámetro inválido para distribución de Bernoulli: p ({p}) debe estar entre 0 y 1.")

        generador = GeneradorBernoulli(p)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionBernoulli(p)
        nombre_distribucion = f"de Bernoulli Be({p:.2f})"

    elif args.distribucion == 'binomial':
        n = args.parametros.get('n')
        p = args.parametros.get('p')
        if n is None or p is None:
            raise ValueError("Parámetros 'n' y 'p' son requeridos para la distribución Binomial.")
        if n < 0 or not (0 <= p <= 1):
            raise ValueError("Parámetros inválidos para distribución Binomial: n >= 0 y 0 <= p <= 1.")

        generador = GeneradorBinomial(int(n), p)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionBinomial(int(n), p)
        nombre_distribucion = f"Binomial Bi({int(n)}, {p:.2f})"

    elif args.distribucion == 'geometrica':
        p = args.parametros.get('p')
        if p is None:
            raise ValueError("Parámetro 'p' es requerido para la distribución Geométrica.")
        if not (0 < p <= 1):
            raise ValueError(f"Parámetro inválido para distribución Geométrica: p ({p}) debe estar en (0, 1].")

        generador = GeneradorGeometrica(p)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionGeometrica(p)
        nombre_distribucion = f"Geométrica Ge({p:.2f})"

    elif args.distribucion == 'binomial_negativa':
        r = args.parametros.get('r')
        p = args.parametros.get('p')
        if r is None or p is None:
            raise ValueError("Parámetros 'r' y 'p' son requeridos para la distribución Binomial Negativa.")
        if r <= 0 or not (0 < p <= 1):
            raise ValueError("Parámetros inválidos para distribución Binomial Negativa: r > 0 y 0 < p <= 1.")

        generador = GeneradorBinomialNegativa(int(r), p)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionBinomialNegativa(int(r), p)
        nombre_distribucion = f"Binomial Negativa BN({int(r)}, {p:.2f})"

    elif args.distribucion == 'beta':
        alpha = args.parametros.get('alpha')
        beta = args.parametros.get('beta')
        if alpha is None or beta is None:
            raise ValueError("Parámetros 'alpha' y 'beta' son requeridos para la distribución Beta.")
        if alpha <= 0 or beta <= 0:
            raise ValueError("Parámetros inválidos para distribución Beta: alpha y beta deben ser mayores que 0.")

        generador = GeneradorBeta(alpha, beta)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionBeta(alpha, beta)
        nombre_distribucion = f"Beta({alpha:.2f}, {beta:.2f})"

    elif args.distribucion == 'chi_cuadrado':
        k = args.parametros.get('k')
        if k is None:
            raise ValueError("Parámetro 'k' es requerido para la distribución Chi-Cuadrado.")
        if k <= 0:
            raise ValueError("Parámetro inválido para distribución Chi-Cuadrado: k debe ser mayor que 0.")

        generador = GeneradorChiCuadrado(int(k))
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionChiCuadrado(int(k))
        nombre_distribucion = f"Chi-Cuadrado χ²({int(k)})"

    elif args.distribucion == 't_student':
        df = args.parametros.get('df')
        if df is None:
            raise ValueError("Parámetro 'df' es requerido para la distribución t de Student.")
        if df <= 0:
            raise ValueError("Parámetro inválido para distribución t de Student: df debe ser mayor que 0.")

        generador = GeneradorTStudent(int(df))
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionTStudent(int(df))
        nombre_distribucion = f"t de Student t({int(df)})"

    elif args.distribucion == 'f':
        df1 = args.parametros.get('df1')
        df2 = args.parametros.get('df2')
        if df1 is None or df2 is None:
            raise ValueError("Parámetros 'df1' y 'df2' son requeridos para la distribución F.")
        if df1 <= 0 or df2 <= 0:
            raise ValueError("Parámetros inválidos para distribución F: df1 y df2 deben ser mayores que 0.")

        generador = GeneradorF(int(df1), int(df2))
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionF(int(df1), int(df2))
        nombre_distribucion = f"F({int(df1)}, {int(df2)})"

    elif args.distribucion == 'log_normal':
        mu = args.parametros.get('mu')
        sigma = args.parametros.get('sigma')
        if mu is None or sigma is None:
            raise ValueError("Parámetros 'mu' y 'sigma' son requeridos para la distribución Log-Normal.")
        if sigma <= 0:
            raise ValueError("Parámetro inválido para distribución Log-Normal: sigma debe ser mayor que 0.")

        generador = GeneradorLogNormal(mu, sigma)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionLogNormal(mu, sigma)
        nombre_distribucion = f"Log-Normal LN({mu:.2f}, {sigma:.2f})"

    elif args.distribucion == 'weibull':
        forma = args.parametros.get('forma')
        escala = args.parametros.get('escala')
        if forma is None or escala is None:
            raise ValueError("Parámetros 'forma' y 'escala' son requeridos para la distribución de Weibull.")
        if forma <= 0 or escala <= 0:
            raise ValueError("Parámetros inválidos para distribución de Weibull: forma y escala deben ser mayores que 0.")

        generador = GeneradorWeibull(forma, escala)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionWeibull(forma, escala)
        nombre_distribucion = f"de Weibull W({forma:.2f}, {escala:.2f})"

    elif args.distribucion == 'gamma':
        shape = args.parametros.get('shape')
        scale = args.parametros.get('scale')
        if shape is None or scale is None:
            raise ValueError("Parámetros 'shape' y 'scale' son requeridos para la distribución Gamma.")
        if shape <= 0 or scale <= 0:
            raise ValueError("Parámetros inválidos para distribución Gamma: shape y scale deben ser mayores que 0.")

        generador = GeneradorGamma(shape, scale)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionGamma(shape, scale)
        nombre_distribucion = f"Gamma Γ({shape:.2f}, {scale:.2f})"

    elif args.distribucion == 'pareto':
        escala = args.parametros.get('escala')
        forma = args.parametros.get('forma')
        if escala is None or forma is None:
            raise ValueError("Parámetros 'escala' y 'forma' son requeridos para la distribución de Pareto.")
        if escala <= 0 or forma <= 0:
            raise ValueError("Parámetros inválidos para distribución de Pareto: escala y forma deben ser mayores que 0.")

        generador = GeneradorPareto(escala, forma)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=decimales_gen)
        distribution = DistribucionPareto(escala, forma)
        nombre_distribucion = f"de Pareto Pa({escala:.2f}, {forma:.2f})"

    else:
        raise ValueError(f"Tipo de distribución no soportado: {args.distribucion}")

    intervalos = []
    frecuencias_observadas = []
    frecuencias_esperadas = []

    prueba_chi = PruebaChiCuadrado(
        serie=numeros,
        distribucion=distribution,
        cantidad_datos_empiricos=cantidad_datos_empiricos,
        nivel_significancia=args.nivel_de_significancia
    )

    resultado_chi_cuadrado = prueba_chi.realizar_prueba(
        es_distribucion_discreta=es_serie_discreta
    )

    meta_datos_chi = {
        'chi_calculado': resultado_chi_cuadrado.chi_cuadrado_calculado,
        'chi_critico': resultado_chi_cuadrado.chi_cuadrado_critico,
        'nivel_significancia': resultado_chi_cuadrado.nivel_significancia,
        'grados_de_libertad': resultado_chi_cuadrado.grados_de_libertad,
        'cantidad_intervalos': resultado_chi_cuadrado.cantidad_intervalos,
        'rechazo_h0': resultado_chi_cuadrado.rechazo_h0,
        'tamano_muestra': resultado_chi_cuadrado.tamano_muestra
    }
    tabla_chi_cuadrado = []

    for i in range(resultado_chi_cuadrado.cantidad_intervalos):
        datos_intervalo = resultado_chi_cuadrado.matriz[i]
        limite_inferior = datos_intervalo[0]
        limite_superior = datos_intervalo[1]
        fe = datos_intervalo[3]
        fo = datos_intervalo[2]
        estadistico = datos_intervalo[4]
        estadistico_acumulado = datos_intervalo[5]

        if es_serie_discreta:
            if limite_inferior == limite_superior:
                etiqueta_intervalo = f"{int(limite_inferior)}"
            else:
                etiqueta_intervalo = f"[{int(limite_inferior)}, {int(limite_superior)}]"
        else:
            if i == resultado_chi_cuadrado.cantidad_intervalos - 1:
                etiqueta_intervalo = f"[{limite_inferior:.2f}, {limite_superior:.2f}]"
            else:
                etiqueta_intervalo = f"[{limite_inferior:.2f}, {limite_superior:.2f})"

        tabla_chi_cuadrado.append({
            'INTERVALO': etiqueta_intervalo,
            'FO': f"{int(fo)}",
            'FE': f"{fe:.2f}",
            'C': f"{estadistico:.2f}",
            'Cac': f"{estadistico_acumulado:.2f}"
        })

        intervalos.append(etiqueta_intervalo)
        frecuencias_observadas.append(fo)
        frecuencias_esperadas.append(round(fe, 2))

    meta_datos_ks = {}
    tabla_ks = []
    if not es_serie_discreta:
        prueba_ks = PruebaKS(
            serie=numeros,
            distribucion=distribution,
            nivel_significancia=args.nivel_de_significancia
        )
        resultado_ks = prueba_ks.realizar_prueba()

        meta_datos_ks = {
            'ks_calculado': resultado_ks.ks_calculado,
            'ks_critico': resultado_ks.ks_critico,
            'nivel_significancia': resultado_ks.nivel_significancia,
            'grados_de_libertad': resultado_ks.grados_de_libertad,
            'cantidad_intervalos': resultado_ks.cantidad_intervalos,
            'rechazo_h0': resultado_ks.rechazo_h0,
            'tamano_muestra': resultado_ks.tamano_muestra
        }

        for i in range(resultado_ks.cantidad_intervalos):
            datos_intervalo = resultado_ks.matriz[i]
            limite_inferior = datos_intervalo[0]
            limite_superior = datos_intervalo[1]
            etiqueta_intervalo = f"[{limite_inferior:.2f}, {limite_superior:.2f})"
            fo = datos_intervalo[2]
            fe = datos_intervalo[3]
            po = datos_intervalo[4]
            pe = datos_intervalo[5]
            poac = datos_intervalo[6]
            peac = datos_intervalo[7]
            diferencia = datos_intervalo[8]
            max_diferencia = datos_intervalo[9]

            if i == resultado_ks.cantidad_intervalos - 1:
                etiqueta_intervalo = f"[{limite_inferior:.2f}, {limite_superior:.2f}]"

            tabla_ks.append({
                'INTERVALO': etiqueta_intervalo,
                'FO': f"{int(fo)}",
                'FE': f"{fe:.2f}",
                'PO': f"{po:.2f}",
                'PE': f"{pe:.2f}",
                'POac': f"{poac:.2f}",
                'PEac': f"{peac:.2f}",
                'DIFERENCIA': f"{diferencia:.2f}",
                'MAX_DIFERENCIA': f"{max_diferencia:.2f}"
            })

    return {
        "numeros": numeros,
        "H0": f"Los números generados siguen una distribución {nombre_distribucion}",
        "meta_datos_chi": meta_datos_chi,
        "tabla_chi_cuadrado": tabla_chi_cuadrado,
        "meta_datos_ks": meta_datos_ks,
        "tabla_ks": tabla_ks,
        "intervalos": intervalos,
        "frecuencias_observadas": frecuencias_observadas,
        "frecuencias_esperadas": frecuencias_esperadas,
        "histograma": None,
        "es_serie_discreta": es_serie_discreta
    }
