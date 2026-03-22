from app.logica_de_negocio.generadores_aleatorios import GeneradorUniforme, GeneradorNormal, GeneradorPoisson, GeneradorExponencial
from app.logica_de_negocio.distribuciones import DistribucionNormal, DistribucionPoisson, DistribucionUniforme, DistribucionExponencial
from app.logica_de_negocio.pruebas_vondad_de_ajuste.prueba_ks import PruebaKS
from app.logica_de_negocio.pruebas_vondad_de_ajuste.prueba_chi_cuadrado import PruebaChiCuadrado

from app.utilidades.historigrama import crear_histograma_mixto
from typing import NamedTuple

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
    es_serie_discreta = True if args.distribucion == 'poisson' else False
    cantidad_datos_empiricos = 0 # Es 0 puesto que el objetivo es verificar si los números generados se ajustan a una distribución teórica con valores ya definidos

    # Generar variables aleatorias según el tipo y parámetros especificados
    if args.distribucion == 'uniforme':
        a = args.parametros.get('a')
        b = args.parametros.get('b')
        
        # Validaciones adicionales por seguridad
        if a is None or b is None:
            raise ValueError("Parámetros 'a' y 'b' son requeridos para la distribución uniforme.")
        if a >= b:
            raise ValueError(f"Parámetros inválidos para distribución uniforme: a ({a}) debe ser menor que b ({b}).")

        generador = GeneradorUniforme(a, b)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=args.decimales_truncar)
        distribution = DistribucionUniforme(a, b)
        nombre_distribucion = f"Uniforme U({a:.2f}, {b:.2f})"

    elif args.distribucion == 'normal':
        media = args.parametros.get('media')
        desviacion_estandar = args.parametros.get('desviacion_estandar')
        
        # Validaciones adicionales por seguridad
        if media is None or desviacion_estandar is None:
            raise ValueError("Parámetros 'media' y 'desviacion_estandar' son requeridos para la distribución normal.")
        if desviacion_estandar <= 0:
            raise ValueError(f"Parámetro inválido para distribución normal: desviacion_estandar ({desviacion_estandar}) debe ser mayor que 0.")

        generador = GeneradorNormal(media, desviacion_estandar)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=args.decimales_truncar)
        distribution = DistribucionNormal(media, desviacion_estandar)
        nombre_distribucion = f"Normal N({media:.2f}, {desviacion_estandar:.2f})"
    
    elif args.distribucion == 'poisson':
        media = args.parametros.get('media')  # ¡Faltaba esta línea!
        
        # Validaciones adicionales por seguridad
        if media is None:
            raise ValueError("Parámetro 'media' es requerido para la distribución de Poisson.")
        if media <= 0:
            raise ValueError(f"Parámetro inválido para distribución de Poisson: media ({media}) debe ser mayor que 0.")

        generador = GeneradorPoisson(media)
        numeros = generador.generar_numeros(args.cantidad_de_valores)
        distribution = DistribucionPoisson(media)
        nombre_distribucion = f"de Poisson P({media:.2f})"

    elif args.distribucion == 'exponencial':
        media = args.parametros.get('media')
        
        # Validaciones adicionales por seguridad
        if media is None:
            raise ValueError("Parámetro 'media' es requerido para la distribución exponencial.")
        if media <= 0:
            raise ValueError(f"Parámetro inválido para distribución exponencial: media ({media}) debe ser mayor que 0.")

        generador = GeneradorExponencial(media)
        numeros = generador.generar_numeros(args.cantidad_de_valores, decimales=args.decimales_truncar)
        distribution = DistribucionExponencial(media)
        nombre_distribucion = f"Exponencial E({media:.2f})"
    else:
        raise ValueError(f"Tipo de distribución no soportado: {args.distribucion}")
    
    # Preparar los datos para el histograma
    intervalos = []
    frecuencias_observadas = []
    frecuencias_esperadas = []

    # Realizar pruebas de bondad de ajuste de chi-cuadrado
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
        datos_intervalo = resultado_chi_cuadrado.matriz[i] # [limite_inferior, limite_superior, frecuencia_observada, frecuencia_esperada, (FO - FE)^2 / FE, acumulado_chi_cuadrado]
        limite_inferior = datos_intervalo[0]
        limite_superior = datos_intervalo[1]
        fe = datos_intervalo[3]
        fo = datos_intervalo[2]
        estadistico = datos_intervalo[4]
        estadistico_acumulado = datos_intervalo[5]
        etiqueta_intervalo = ''
        
        # El último intervalo es cerrado por la derecha, por lo que el límite superior se muestra con corchete cerrado
        if args.distribucion == 'poisson' and not limite_superior: 
            # Para Poisson, el último intervalo puede no tener límite superior definido puesto que es discreta
            etiqueta_intervalo = f"{int(limite_inferior)}"
        elif args.distribucion == 'poisson':
            if i == resultado_chi_cuadrado.cantidad_intervalos - 1:
                etiqueta_intervalo = f"[{int(limite_inferior)}, {int(limite_superior)}]"
            else:
                etiqueta_intervalo = f"[{int(limite_inferior)}, {int(limite_superior)})"
        else:
            if i == resultado_chi_cuadrado.cantidad_intervalos - 1:
                etiqueta_intervalo = f"[{limite_inferior:.2f}, {limite_superior:.2f}]"
            else:
                etiqueta_intervalo = f"[{limite_inferior:.2f}, {limite_superior:.2f})"

        # Agregar los datos del intervalo a la tabla de chi-cuadrado
        tabla_chi_cuadrado.append({
                'INTERVALO': etiqueta_intervalo,
                'FO': f"{int(fo)}",
                'FE': f"{fe:.2f}",
                'C': f"{estadistico:.2f}",
                'Cac': f"{estadistico_acumulado:.2f}"
            })
        
        # Agregar los datos del intervalo a las listas para el histograma
        intervalos.append(etiqueta_intervalo)
        frecuencias_observadas.append(fo)
        frecuencias_esperadas.append(fe)


    # Realizar pruebas de bondad de Kolmogorov-Smirnov solo para distribuciones continuas
    meta_datos_ks = {}
    tabla_ks = []
    if not es_serie_discreta:
        prueba_ks = PruebaKS(serie=numeros, distribucion=distribution, nivel_significancia=args.nivel_de_significancia)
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
            datos_intervalo = resultado_ks.matriz[i] #[limite_inferior, limite_superior, FO, FE, PO, PE, POac, PEac, diferencia, max_diferencia]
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

            # El último intervalo es cerrado por la derecha, por lo que el límite superior se muestra con corchete cerrado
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

    # Crear histograma mixto
    histograma = crear_histograma_mixto(intervalos, frecuencias_observadas, frecuencias_esperadas)

    return {
        "numeros": numeros,
        "H0": f"Los números generados siguen una distribución {nombre_distribucion}",
        "meta_datos_chi": meta_datos_chi,
        "tabla_chi_cuadrado": tabla_chi_cuadrado,
        "meta_datos_ks": meta_datos_ks,
        "tabla_ks": tabla_ks,
        "histograma": histograma,
        "es_serie_discreta": es_serie_discreta
    }