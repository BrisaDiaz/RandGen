import math
from typing import List
from app.logica_de_negocio.distribuciones import Distribucion
from app.utilidades.numero_primo import siguiente_numero_primo
from scipy.stats import ksone


class ResultadoPruebaKS:
    """Resultado de la prueba de Kolmogorov-Smirnov."""

    def __init__(
            self,
            ks_calculado: float,
            ks_critico: float,
            grados_de_libertad: int,
            nivel_significancia: float,
            tamano_muestra: int,
            cantidad_intervalos: int,
            matriz: List[List[float]],
            rechazo_h0: bool,
    ):
        self.ks_calculado = ks_calculado
        self.ks_critico = ks_critico
        self.grados_de_libertad = grados_de_libertad
        self.nivel_significancia = nivel_significancia
        self.tamano_muestra = tamano_muestra
        self.cantidad_intervalos = cantidad_intervalos
        self.matriz = matriz
        self.rechazo_h0 = rechazo_h0

    def __repr__(self) -> str:
        return (
            f"ResultadoPruebaKS("
            f"KS_calc={self.ks_calculado:.4f}, "
            f"KS_crit={self.ks_critico:.4f}, "
            f"gl={self.grados_de_libertad}, "
            f"n={self.tamano_muestra}, "
            f"rechazo_H0={self.rechazo_h0})"
        )


class PruebaKS:
    """Clase para realizar la prueba de bondad de ajuste Kolmogorov-Smirnov."""

    def __init__(
            self,
            serie: List[float],
            nivel_significancia: float,
            distribucion: Distribucion,
    ):
        """
        Args:
            serie: Lista de números a analizar
            tamano_muestra: Tamaño de la muestra (N)
            distribucion: Distribución teórica (H0)
        """
        self.serie = sorted(serie)  # Ordenar para cálculos de acumulados
        self.tamano_muestra = len(serie)
        self.nivel_significancia = nivel_significancia
        self.distribucion = distribucion
        self.cantidad_intervalos = siguiente_numero_primo(
            round(math.sqrt(self.tamano_muestra))
        )

        self.matriz: List[List[float]] = []
        # [limite_inferior, limite_superior, FO, FE, PO, PE, POac, PEac, diferencia, max_diferencia]
        self.ks_calculado: float = 0.0
        self.ks_critico: float = 0.0

    def _calcular_matriz_continua(self) -> None:
        """Calcula la matriz para distribuciones continuas (intervalos de igual ancho)."""
        matriz: List[List[float]] = []
        min_serie = min(self.serie)
        max_serie = max(self.serie)
        ancho_intervalo = (max_serie - min_serie) / self.cantidad_intervalos

        for i in range(self.cantidad_intervalos):
            limite_inferior = min_serie + i * ancho_intervalo
            limite_superior = limite_inferior + ancho_intervalo
            # [LI, LS, FO, FE, PO, PE, POac, PEac, diferencia, max_diferencia]
            matriz.append([limite_inferior, limite_superior, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])

        self.matriz = matriz

    def _calcular_frecuencias(self) -> None:
        """Calcula frecuencias observadas y esperadas (SIN estadísticos aún)."""
        # Calcular frecuencia observada (FO)
        for numero in self.serie:
            for fila in self.matriz:
                limite_inferior, limite_superior = fila[0], fila[1]
                # Límite superior exclusivo
                if limite_inferior <= numero < limite_superior:
                    fila[2] += 1  # Incrementar FO
                    break

        # Calcular frecuencia esperada (FE) para cada intervalo
        from collections import namedtuple
        Args = namedtuple('Args', ['limite_inferior', 'limite_superior', 'tamano_muestra', 'cant_intervalos'])

        for fila in self.matriz:
            limite_inferior, limite_superior = fila[0], fila[1]

            args = Args(
                limite_inferior=limite_inferior,
                limite_superior=limite_superior,
                tamano_muestra=self.tamano_muestra,
                cant_intervalos=self.cantidad_intervalos
            )

            fe = self.distribucion.calcular_frecuencia_esperada(args)
            fila[3] = fe  # Guardar FE

    def _combinar_intervalos(self, indice: int) -> None:
        """Combina un intervalo con el siguiente si su FE es menor a 5."""
        if indice >= len(self.matriz) - 1:
            # Si es el último, se combina con el anterior
            indice = len(self.matriz) - 2
            if indice < 0:
                return

        actual = self.matriz[indice]
        siguiente = self.matriz[indice + 1]

        # Combinar: actualizar límites y sumar valores
        actual[1] = siguiente[1]  # Actualizar límite superior
        actual[2] += siguiente[2]  # Sumar FO
        actual[3] += siguiente[3]  # Sumar FE

        # Eliminar el intervalo combinado
        self.matriz.pop(indice + 1)

        # Actualizar cantidad de intervalos
        self.cantidad_intervalos = len(self.matriz)

        # Verificar si el nuevo intervalo combinado aún tiene FE < 5
        if actual[3] < 5:
            self._combinar_intervalos(indice)

    def _combinar_intervalos_por_fe(self) -> None:
        """Combina intervalos con FE < 5 hasta que todos tengan FE >= 5."""
        i = 0
        while i < len(self.matriz):
            if self.matriz[i][3] < 5:
                self._combinar_intervalos(i)
                # No incrementamos i porque los índices cambiaron
            else:
                i += 1

    def _calcular_probabilidades_y_acumulados(self) -> None:
        """Calcula PO, PE, POac, PEac, diferencias y máximo (DESPUÉS de combinar intervalos)."""
        n = self.tamano_muestra
        po_acumulado = 0.0
        pe_acumulado = 0.0
        max_diferencia = 0.0

        for fila in self.matriz:
            # Calcular probabilidades (frecuencias relativas)
            po = fila[2] / n
            pe = fila[3] / n
            fila[4] = po  # PO
            fila[5] = pe  # PE

            # Acumular
            po_acumulado += po
            pe_acumulado += pe
            fila[6] = po_acumulado  # POac
            fila[7] = pe_acumulado  # PEac

            # Calcular diferencia absoluta entre acumulados
            diferencia = abs(po_acumulado - pe_acumulado)
            fila[8] = diferencia  # |POac - PEac|

            # Actualizar máxima diferencia
            if diferencia > max_diferencia:
                max_diferencia = diferencia
            fila[9] = max_diferencia  # MAX

        # El estadístico KS es la máxima diferencia absoluta
        self.ks_calculado = max_diferencia

    def _calcular_ks_critico(self) -> None:
        """Calcula el valor crítico de KS usando ksone con corrección para muestras grandes."""
        n = self.tamano_muestra
        alpha = self.nivel_significancia

        # Diccionario de coeficientes para diferentes niveles de significancia
        coeficientes = {
            0.2: 1.07,
            0.1: 1.22,
            0.05: 1.36,
            0.02: 1.52,
            0.01: 1.63,
            0.005: 1.73,
            0.002: 1.85,
            0.001: 1.95,
        }

        if n <= 30:
            # Para muestras pequeñas, usar valores exactos de ksone
            self.ks_critico = ksone.ppf(1 - alpha / 2, n)
        else:
            # Para muestras grandes, usar aproximación asintótica con coeficientes del diccionario
            if alpha in coeficientes:
                c_alpha = coeficientes[alpha]
            else:
                # Encontrar el alpha más cercano
                alphas_ordenados = sorted(coeficientes.keys())
                alpha_cercano = min(alphas_ordenados, key=lambda x: abs(x - alpha))
                c_alpha = coeficientes[alpha_cercano]

            self.ks_critico = c_alpha / math.sqrt(n)

    def realizar_prueba(self) -> ResultadoPruebaKS:
        """
        Realiza la prueba de Kolmogorov-Smirnov completa.

        Returns:
            ResultadoPruebaKS con todos los valores calculados
        """
        # 1. Calcular matriz de intervalos
        self._calcular_matriz_continua()

        # 2. Calcular frecuencias (FO, FE)
        self._calcular_frecuencias()

        # 3. Combinar intervalos con FE < 5
        self._combinar_intervalos_por_fe()

        # 4. Calcular probabilidades, acumulados y estadísticos
        self._calcular_probabilidades_y_acumulados()

        # 5. Calcular valor crítico
        self._calcular_ks_critico()

        # 6. Decisión
        rechazo_h0 = self.ks_calculado > self.ks_critico

        return ResultadoPruebaKS(
            ks_calculado=self.ks_calculado,
            ks_critico=self.ks_critico,
            grados_de_libertad=self.cantidad_intervalos - 1,
            tamano_muestra=self.tamano_muestra,
            cantidad_intervalos=self.cantidad_intervalos,
            nivel_significancia=self.nivel_significancia,
            matriz=self.matriz,
            rechazo_h0=rechazo_h0,
        )


# Ejemplo de uso
if __name__ == "__main__":
    import random
    from app.logica_de_negocio.generadores_aleatorios import (
        GeneradorUniforme,
        GeneradorNormal,
        GeneradorExponencial,
    )
    from app.logica_de_negocio.distribuciones import (
        DistribucionUniforme,
        DistribucionNormal,
        DistribucionExponencial,
    )

    # Fijar semilla para reproducibilidad
    random.seed(42)
    ALPHA = 0.001

    # ============================================================
    # EJEMPLO 1: UNIFORME
    # ============================================================
    print("\n" + "=" * 110)
    print("EJEMPLO 1: UNIFORME U(0, 10)")
    print("=" * 110)

    # Generar muestra con generador uniforme
    print("\n▶ Generando muestra aleatoria con GeneradorUniforme...")
    gen_uniforme = GeneradorUniforme(0, 10)
    muestra_uniforme = gen_uniforme.generar_numeros(200)
    print(f"   Muestra generada: {len(muestra_uniforme)} números")
    print(f"   Primeros 10: {[round(x, 2) for x in muestra_uniforme[:10]]}")

    # Crear distribución teórica uniforme (H0)
    distribucion_uniforme = DistribucionUniforme(a=0, b=10)

    # Realizar prueba KS
    print("\n▶ Realizando prueba de Kolmogorov-Smirnov...")
    prueba_ks_uniforme = PruebaKS(
        serie=muestra_uniforme,
        tamano_muestra=len(muestra_uniforme),
        nivel_significancia=ALPHA,
        distribucion=distribucion_uniforme,
    )

    resultado_uniforme = prueba_ks_uniforme.realizar_prueba()

    print(f"\n▶ RESULTADO PRUEBA KS - UNIFORME:")
    print(f"   KS calculado = {resultado_uniforme.ks_calculado:.4f}")
    print(f"   KS crítico (α={ALPHA}) = {resultado_uniforme.ks_critico:.4f}")
    print(f"   Grados de libertad = {resultado_uniforme.grados_de_libertad}")
    print(f"   Nivel de significancia = {resultado_uniforme.nivel_significancia}")
    print(f"   Cantidad de intervalos final = {resultado_uniforme.cantidad_intervalos}")
    print(f"   Decisión: {'RECHAZAR H0' if resultado_uniforme.rechazo_h0 else 'NO RECHAZAR H0'}")
    print(
        f"   Interpretación: Los datos {'NO SIGUEN' if resultado_uniforme.rechazo_h0 else 'SÍ SIGUEN'} una distribución uniforme")

    print(f"\n▶ Matriz de intervalos:")
    print(f"{'Intervalo':>15} {'FO':>6} {'FE':>10} {'PO':>10} {'PE':>10} {'POac':>10} {'PEac':>10} {'|PEac - PEac|':>10} {'MAX':>10}")
    print("-" * 110)

    n = len(muestra_uniforme)
    for i, fila in enumerate(resultado_uniforme.matriz):
        if i < len(resultado_uniforme.matriz) - 1:
            # Intervalos intermedios: [inferior, superior)
            print(
                f"  [{fila[0]:.2f} - {fila[1]:.2f}) "
                f"{fila[2]:>6.0f} {fila[3]:>10.2f} "
                f"{fila[4]:>10.4f} {fila[5]:>10.4f} "
                f"{fila[6]:>10.4f} {fila[7]:>10.4f} "
                f"{fila[8]:>10.4f} {fila[9]:>10.4f}"
            )
        else:
            # Último intervalo: [inferior, superior] (inclusivo)
            print(
                f"  [{fila[0]:.2f} - {fila[1]:.2f}] "
                f"{fila[2]:>6.0f} {fila[3]:>10.2f} "
                f"{fila[4]:>10.4f} {fila[5]:>10.4f} "
                f"{fila[6]:>10.4f} {fila[7]:>10.4f} "
                f"{fila[8]:>10.4f} {fila[9]:>10.4f}"
            )

    # ============================================================
    # EJEMPLO 2: NORMAL
    # ============================================================
    print("\n" + "=" * 110)
    print("EJEMPLO 2: NORMAL N(μ=5, σ=2)")
    print("=" * 110)

    # Generar muestra con generador normal
    print("\n▶ Generando muestra aleatoria con GeneradorNormal...")
    gen_normal = GeneradorNormal(5, 2)
    muestra_normal = gen_normal.generar_numeros(200)
    print(f"   Muestra generada: {len(muestra_normal)} números")
    print(f"   Primeros 10: {[round(x, 2) for x in muestra_normal[:10]]}")

    # Crear distribución teórica normal (H0)
    distribucion_normal = DistribucionNormal(media=5, desviacion_estandar=2)

    # Realizar prueba KS
    print("\n▶ Realizando prueba de Kolmogorov-Smirnov...")
    prueba_ks_normal = PruebaKS(
        serie=muestra_normal,
        tamano_muestra=len(muestra_normal),
        nivel_significancia=ALPHA,
        distribucion=distribucion_normal,
    )

    resultado_normal = prueba_ks_normal.realizar_prueba()

    print(f"\n▶ RESULTADO PRUEBA KS - NORMAL:")
    print(f"   KS calculado = {resultado_normal.ks_calculado:.4f}")
    print(f"   KS crítico (α={ALPHA}) = {resultado_normal.ks_critico:.4f}")
    print(f"   Grados de libertad = {resultado_normal.grados_de_libertad}")
    print(f"   Nivel de significancia = {resultado_normal.nivel_significancia}")
    print(f"   Cantidad de intervalos final = {resultado_normal.cantidad_intervalos}")
    print(f"   Decisión: {'RECHAZAR H0' if resultado_normal.rechazo_h0 else 'NO RECHAZAR H0'}")
    print(
        f"   Interpretación: Los datos {'NO SIGUEN' if resultado_normal.rechazo_h0 else 'SÍ SIGUEN'} una distribución normal")

    print(f"\n▶ Matriz de intervalos:")
    print(f"{'Intervalo':>15} {'FO':>6} {'FE':>10} {'PO':>10} {'PE':>10} {'POac':>10} {'PEac':>10} {'|PEac - PEac|':>10} {'MAX':>10}")
    print("-" * 110)

    n = len(muestra_normal)
    for i, fila in enumerate(resultado_normal.matriz):
        if i < len(resultado_normal.matriz) - 1:
            print(
                f"  [{fila[0]:.2f} - {fila[1]:.2f}) "
                f"{fila[2]:>6.0f} {fila[3]:>10.2f} "
                f"{fila[4]:>10.4f} {fila[5]:>10.4f} "
                f"{fila[6]:>10.4f} {fila[7]:>10.4f} "
                f"{fila[8]:>10.4f} {fila[9]:>10.4f}"
            )
        else:
            print(
                f"  [{fila[0]:.2f} - {fila[1]:.2f}] "
                f"{fila[2]:>6.0f} {fila[3]:>10.2f} "
                f"{fila[4]:>10.4f} {fila[5]:>10.4f} "
                f"{fila[6]:>10.4f} {fila[7]:>10.4f} "
                f"{fila[8]:>10.4f} {fila[9]:>10.4f}"
            )

    # ============================================================
    # EJEMPLO 3: EXPONENCIAL
    # ============================================================
    print("\n" + "=" * 110)
    print("EJEMPLO 3: EXPONENCIAL Exp(media=2)")
    print("=" * 110)

    # Generar muestra con generador exponencial
    print("\n▶ Generando muestra aleatoria con GeneradorExponencial...")
    gen_exponencial = GeneradorExponencial(2)
    muestra_exponencial = gen_exponencial.generar_numeros(200)
    print(f"   Muestra generada: {len(muestra_exponencial)} números")
    print(f"   Primeros 10: {[round(x, 2) for x in muestra_exponencial[:10]]}")

    # Crear distribución teórica exponencial (H0)
    distribucion_exponencial = DistribucionExponencial(media=2)

    # Realizar prueba KS
    print("\n▶ Realizando prueba de Kolmogorov-Smirnov...")
    prueba_ks_exponencial = PruebaKS(
        serie=muestra_exponencial,
        tamano_muestra=len(muestra_exponencial),
        nivel_significancia=ALPHA,
        distribucion=distribucion_exponencial,
    )

    resultado_exponencial = prueba_ks_exponencial.realizar_prueba()

    print(f"\n▶ RESULTADO PRUEBA KS - EXPONENCIAL:")
    print(f"   KS calculado = {resultado_exponencial.ks_calculado:.4f}")
    print(f"   KS crítico (α={ALPHA}) = {resultado_exponencial.ks_critico:.4f}")
    print(f"   Grados de libertad = {resultado_exponencial.grados_de_libertad}")
    print(f"   Nivel de significancia = {resultado_exponencial.nivel_significancia}")
    print(f"   Cantidad de intervalos final = {resultado_exponencial.cantidad_intervalos}")
    print(f"   Decisión: {'RECHAZAR H0' if resultado_exponencial.rechazo_h0 else 'NO RECHAZAR H0'}")
    print(
        f"   Interpretación: Los datos {'NO SIGUEN' if resultado_exponencial.rechazo_h0 else 'SÍ SIGUEN'} una distribución exponencial")

    print(f"\n▶ Matriz de intervalos:")
    print(f"{'Intervalo':>15} {'FO':>6} {'FE':>10} {'PO':>10} {'PE':>10} {'POac':>10} {'PEac':>10} {'|PEac - PEac|':>10} {'MAX':>10}")
    print("-" * 110)

    n = len(muestra_exponencial)
    for i, fila in enumerate(resultado_exponencial.matriz):
        if i < len(resultado_exponencial.matriz) - 1:
            print(
                f"  [{fila[0]:.2f} - {fila[1]:.2f}) "
                f"{fila[2]:>6.0f} {fila[3]:>10.2f} "
                f"{fila[4]:>10.4f} {fila[5]:>10.4f} "
                f"{fila[6]:>10.4f} {fila[7]:>10.4f} "
                f"{fila[8]:>10.4f} {fila[9]:>10.4f}"
            )
        else:
            print(
                f"  [{fila[0]:>.2f} - {fila[1]:>.2f}] "
                f"{fila[2]:>6.0f} {fila[3]:>10.2f} "
                f"{fila[4]:>10.4f} {fila[5]:>10.4f} "
                f"{fila[6]:>10.4f} {fila[7]:>10.4f} "
                f"{fila[8]:>10.4f} {fila[9]:>10.4f}"
            )

