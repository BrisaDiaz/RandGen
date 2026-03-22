import math
from typing import List
from scipy.stats import chi2
from app.logica_de_negocio.distribuciones import Distribucion
from app.utilidades.numero_primo import siguiente_numero_primo

class ResultadoPruebaChiCuadrado:
    """Resultado de la prueba de chi-cuadrado."""

    def __init__(
            self,
            chi_cuadrado_calculado: float,
            chi_cuadrado_critico: float,
            grados_de_libertad: int,
            nivel_significancia: float,
            cantidad_intervalos: int,
            tamano_muestra: int,
            matriz: List[List[float]],
            rechazo_h0: bool,
    ):
        self.chi_cuadrado_calculado = chi_cuadrado_calculado
        self.chi_cuadrado_critico = chi_cuadrado_critico
        self.grados_de_libertad = grados_de_libertad
        self.nivel_significancia = nivel_significancia
        self.cantidad_intervalos = cantidad_intervalos
        self.matriz = matriz
        self.rechazo_h0 = rechazo_h0
        self.tamano_muestra = tamano_muestra

    def __repr__(self) -> str:
        return (
            f"ResultadoPruebaChiCuadrado("
            f"χ²_calc={self.chi_cuadrado_calculado:.4f}, "
            f"χ²_crit={self.chi_cuadrado_critico:.4f}, "
            f"gl={self.grados_de_libertad}, "
            f"α={self.nivel_significancia}, "
            f"intervalos={self.cantidad_intervalos}, "
            f"tamaño_muestra={self.tamano_muestra}, "
            f"rechazo_H0={self.rechazo_h0})"
        )


class PruebaChiCuadrado:
    """Clase para realizar la prueba de bondad de ajuste chi-cuadrado."""

    def __init__(
            self,
            serie: List[float],
            distribucion: Distribucion,
            cantidad_datos_empiricos: int,
            nivel_significancia: float,
    ):
        """
        Args:
            serie: Lista de números a analizar
            distribucion: Distribución teórica (H0)
            cantidad_datos_empiricos: Número de parámetros estimados (m)
            nivel_significancia: Nivel de significancia (alpha)
        """
        self.serie = serie
        self.tamano_muestra = len(serie)  # N
        self.distribucion = distribucion
        self.cantidad_datos_empiricos = cantidad_datos_empiricos  # m
        self.nivel_significancia = nivel_significancia  # alpha

        # Por defecto se calcula una cantidad de intervalos para una distribución continua.
        # Si la distribución es discreta se recalcula la cantidad de intervalos en el método calcular_matriz_discreta.
        self.cantidad_intervalos = siguiente_numero_primo(round(math.sqrt(self.tamano_muestra)))  # k
        self.grados_de_libertad = self.cantidad_intervalos - 1 - cantidad_datos_empiricos  # v = k - 1 - m

        self.matriz: List[List[
            float]] = []  # [limite_inferior, limite_superior, frecuencia_observada, frecuencia_esperada, (FO - FE)^2 / FE, acumulado_chi_cuadrado]
        self.chi_cuadrado_calculado: float = 0.0
        self.chi_cuadrado_critico: float = 0.0

    def _calcular_matriz_discreta(self) -> None:
        """Calcula la matriz para distribuciones discretas (cada valor único es un intervalo)."""
        matriz: List[List[float]] = []
        # Obtener los valores únicos de la serie y ordenarlos de menor a mayor
        valores_unicos = sorted(set(self.serie))

        for valor in valores_unicos:
            # [valor, valor, frecuencia_observada, frecuencia_esperada, (FO-FE)^2/FE, acumulado]
            matriz.append([float(valor), float(valor), 0.0, 0.0, 0.0, 0.0])

        self.cantidad_intervalos = len(matriz)
        self.grados_de_libertad = self.cantidad_intervalos - 1 - self.cantidad_datos_empiricos
        self.matriz = matriz

    def _calcular_matriz_continua(self) -> None:
        """Calcula la matriz para distribuciones continuas (intervalos de igual ancho)."""
        matriz: List[List[float]] = []
        min_serie = min(self.serie)
        max_serie = max(self.serie)
        ancho_intervalo = (max_serie - min_serie) / self.cantidad_intervalos

        for i in range(self.cantidad_intervalos):
            limite_inferior = min_serie + i * ancho_intervalo
            limite_superior = limite_inferior + ancho_intervalo
            # [limite_inferior, limite_superior, frecuencia_observada, frecuencia_esperada, (FO-FE)^2/FE, acumulado]
            matriz.append([limite_inferior, limite_superior, 0.0, 0.0, 0.0, 0.0])

        self.matriz = matriz

    def _calcular_frecuencias(self, es_distribucion_discreta: bool = False) -> None:
        """Calcula frecuencias observadas y esperadas."""
        # Calcular frecuencia observada (FO)
        for numero in self.serie:
            for fila in self.matriz:
                limite_inferior, limite_superior = fila[0], fila[1]

                if es_distribucion_discreta:
                    # Para una distribución discreta, el número se compara con el límite inferior del intervalo,
                    # ya que cada intervalo representa un valor único.
                    if numero == limite_inferior:
                        fila[2] += 1
                        break
                else:
                    # El límite superior es exclusivo, por eso se usa <
                    if limite_inferior <= numero < limite_superior:
                        fila[2] += 1  # Incrementar frecuencia observada
                        break

        # Calcular frecuencia esperada (FE)
        for fila in self.matriz:
            limite_inferior, limite_superior = fila[0], fila[1]

            # Crear argumentos para el cálculo de frecuencia esperada
            from collections import namedtuple
            Args = namedtuple('Args', ['limite_inferior', 'limite_superior', 'tamano_muestra', 'cant_intervalos'])
            args = Args(
                limite_inferior=limite_inferior,
                limite_superior=limite_superior,
                tamano_muestra=self.tamano_muestra,
                cant_intervalos=self.cantidad_intervalos
            )

            fe = self.distribucion.calcular_frecuencia_esperada(args)
            fila[3] = fe  # Guardar frecuencia esperada

        # Calcular intervalos con frecuencia esperada < 5
        i = 0
        while i < len(self.matriz):
            if self.matriz[i][3] < 5:
                self._combinar_intervalos(i, es_distribucion_discreta)
                # No incrementamos i porque los índices cambiaron
            else:
                i += 1

        # Si es distribución discreta, ajustar la FE del último intervalo
        if es_distribucion_discreta and self.matriz:
            suma_fe = sum(fila[3] for fila in self.matriz)
            ultima_fila = self.matriz[-1]
            # Ajustar para que la suma total sea igual al tamaño de la muestra
            ultima_fila[3] = self.tamano_muestra - (suma_fe - ultima_fila[3])

    def _calcular_estadisticos(self):
        """Calcula los estadísticos (FO-FE)^2/FE y acumulados"""
        chi_cuadrado_acumulado = 0.0
        for fila in self.matriz:
            fe = fila[3]
            if fe > 0:
                estadistico = (fila[2] - fe) ** 2 / fe
                fila[4] = estadistico  # Guardar (FO - FE)^2 / FE
                chi_cuadrado_acumulado += estadistico
                fila[5] = chi_cuadrado_acumulado  # Guardar acumulado
            else:
                fila[4] = 0.0
                fila[5] = chi_cuadrado_acumulado

        # El estadístico de prueba es el acumulado del último intervalo
        if self.matriz:
            self.chi_cuadrado_calculado = self.matriz[-1][5]

    def _combinar_intervalos(self, indice: int, es_distribucion_discreta: bool = False) -> None:
        """Combina un intervalo con el siguiente si su FE es menor a 5."""
        if indice >= len(self.matriz) - 1:
            # Si es el último, se combina con el anterior
            indice = len(self.matriz) - 2
            if indice < 0:
                return  # No hay suficientes intervalos

        actual = self.matriz[indice]
        siguiente = self.matriz[indice + 1]

        # Para distribución discreta, los límites son valores específicos
        if es_distribucion_discreta:
            # Mantener el límite inferior del actual y el superior del siguiente
            # Pero para discretas, esto crea un intervalo que agrupa varios valores
            actual[1] = siguiente[1]  # Actualizar límite superior
        else:
            # Para continuas, actualizar límite superior normalmente
            actual[1] = siguiente[1]

        # Combinar frecuencias
        actual[2] += siguiente[2]  # Sumar FO
        actual[3] += siguiente[3]  # Sumar FE

        # NO sumamos los estadísticos aquí porque se recalcularán después
        # Solo reiniciamos los valores temporales
        actual[4] = 0.0
        actual[5] = 0.0

        # Eliminar el intervalo combinado
        self.matriz.pop(indice + 1)

        # Actualizar cantidad de intervalos y grados de libertad
        self.cantidad_intervalos = len(self.matriz)
        self.grados_de_libertad = self.cantidad_intervalos - 1 - self.cantidad_datos_empiricos

        # Verificar si el nuevo intervalo combinado aún tiene FE < 5
        if actual[3] < 5:
            self._combinar_intervalos(indice, es_distribucion_discreta)

    def calcular_chi_cuadrado_critico(self) -> None:
        """Calcula el valor crítico de chi-cuadrado usando scipy.stats."""
        if self.grados_de_libertad > 0:
            self.chi_cuadrado_critico = chi2.ppf(1 - self.nivel_significancia, self.grados_de_libertad)
        else:
            self.chi_cuadrado_critico = float('inf')  # Si gl es 0 o negativo, no se puede rechazar H0

    def realizar_prueba(
            self, es_distribucion_discreta: bool
    ) -> ResultadoPruebaChiCuadrado:
        """
        Realiza la prueba de chi-cuadrado completa.

        Args:
            es_distribucion_discreta: True si la distribución es discreta, False si es continua

        Returns:
            ResultadoPruebaChiCuadrado con todos los valores calculados
        """
        # Calcular matriz según el tipo de distribución
        if es_distribucion_discreta:
            self._calcular_matriz_discreta()
        else:
            self._calcular_matriz_continua()

        # Calcular frecuencias
        self._calcular_frecuencias(es_distribucion_discreta)

        # Calcular estadísticos
        self._calcular_estadisticos()

        # Calcular valor crítico
        self.calcular_chi_cuadrado_critico()

        # Decisión: rechazar H0 si el estadístico calculado es mayor que el crítico
        rechazo_h0 = self.chi_cuadrado_calculado > self.chi_cuadrado_critico

        return ResultadoPruebaChiCuadrado(
            chi_cuadrado_calculado=self.chi_cuadrado_calculado,
            chi_cuadrado_critico=self.chi_cuadrado_critico,
            grados_de_libertad=self.grados_de_libertad,
            nivel_significancia=self.nivel_significancia,
            cantidad_intervalos=self.cantidad_intervalos,
            matriz=self.matriz,
            rechazo_h0=rechazo_h0,
            tamano_muestra=self.tamano_muestra
        )


# Ejemplo de uso
if __name__ == "__main__":
    import random
    from app.logica_de_negocio.generadores_aleatorios import GeneradorUniforme, GeneradorPoisson
    from app.logica_de_negocio.distribuciones import DistribucionUniforme, DistribucionPoisson

    # Fijar semilla para reproducibilidad
    random.seed(42)

    # ============================================================
    # EJEMPLO 1: DISTRIBUCIÓN CONTINUA - UNIFORME
    # ============================================================
    print("\n" + "=" * 70)
    print("EJEMPLO 1: DISTRIBUCIÓN CONTINUA - UNIFORME U(0, 10)")
    print("=" * 70)

    # Generar muestra con generador uniforme
    print("\n▶ Generando muestra aleatoria con GeneradorUniforme...")
    gen_uniforme = GeneradorUniforme(0, 10)
    muestra_uniforme = gen_uniforme.generar_numeros(200)
    print(f"   Muestra generada: {len(muestra_uniforme)} números")
    print(f"   Primeros 10: {[round(x, 2) for x in muestra_uniforme[:10]]}")

    # Crear distribución teórica uniforme (H0)
    distribucion_uniforme = DistribucionUniforme(a=0, b=10)

    # Realizar prueba
    print("\n▶ Realizando prueba de chi-cuadrado...")
    prueba_uniforme = PruebaChiCuadrado(
        serie=muestra_uniforme,
        distribucion=distribucion_uniforme,
        cantidad_datos_empiricos=0,  # 0 parámetros estimados para uniforme
        nivel_significancia=0.05,
    )

    resultado_uniforme = prueba_uniforme.realizar_prueba(
        es_distribucion_discreta=False
    )

    print(f"\n▶ RESULTADO PRUEBA UNIFORME:")
    print(f"   χ² calculado = {resultado_uniforme.chi_cuadrado_calculado:.4f}")
    print(f"   χ² crítico = {resultado_uniforme.chi_cuadrado_critico:.4f}")
    print(f"   Grados de libertad = {resultado_uniforme.grados_de_libertad}")
    print(f"   Nivel de significancia = {resultado_uniforme.nivel_significancia}")
    print(f"   Cantidad de intervalos final = {resultado_uniforme.cantidad_intervalos}")
    print(f"   Decisión: {'RECHAZAR H0' if resultado_uniforme.rechazo_h0 else 'NO RECHAZAR H0'}")
    print(
        f"   Interpretación: Los datos {'NO SIGUEN' if resultado_uniforme.rechazo_h0 else 'SÍ SIGUEN'} una distribución uniforme")

    print(f"\n▶ Matriz de intervalos:")
    print(f"{'   Intervalo':>10} {'FO':>8} {'FE':>8} {'(FO-FE)^2/FE':>15} {'Acum':>8}")
    print("-" * 70)
    for i, fila in enumerate(resultado_uniforme.matriz):
        if i < len(resultado_uniforme.matriz) - 1:
            # Intervalos intermedios: [inferior, superior)
            print(
                f"   [{fila[0]:>.2f} - {fila[1]:>.2f})  {fila[2]:>8.0f} {fila[3]:>8.2f} {fila[4]:>15.4f} {fila[5]:>8.4f}")
        else:
            # Último intervalo: [inferior, superior] (inclusivo)
            print(
                f"   [{fila[0]:>.2f} - {fila[1]:>.2f}]  {fila[2]:>8.0f} {fila[3]:>8.2f} {fila[4]:>15.4f} {fila[5]:>8.4f}")

    # ============================================================
    # EJEMPLO 2: DISTRIBUCIÓN DISCRETA - POISSON
    # ============================================================
    print("\n" + "=" * 70)
    print("EJEMPLO 2: DISTRIBUCIÓN DISCRETA - POISSON P(λ=3)")
    print("=" * 70)

    # Generar muestra con generador Poisson
    print("\n▶ Generando muestra aleatoria con GeneradorPoisson...")
    gen_poisson = GeneradorPoisson(3)
    muestra_poisson = gen_poisson.generar_numeros(150)
    print(f"   Muestra generada: {len(muestra_poisson)} números")
    print(f"   Primeros 10: {muestra_poisson[:10]}")
    print(f"   Valores únicos: {sorted(set(muestra_poisson))}")

    # Crear distribución teórica Poisson (H0)
    distribucion_poisson = DistribucionPoisson(media=3)

    # Realizar prueba
    print("\n▶ Realizando prueba de chi-cuadrado...")
    prueba_poisson = PruebaChiCuadrado(
        serie=muestra_poisson,
        distribucion=distribucion_poisson,
        cantidad_datos_empiricos=0,  # 0 parámetros estimados (usamos media conocida)
        nivel_significancia=0.05,
    )

    resultado_poisson = prueba_poisson.realizar_prueba(
        es_distribucion_discreta=True
    )

    print(f"\n▶ RESULTADO PRUEBA POISSON:")
    print(f"   χ² calculado = {resultado_poisson.chi_cuadrado_calculado:.4f}")
    print(f"   χ² crítico = {resultado_poisson.chi_cuadrado_critico:.4f}")
    print(f"   Grados de libertad = {resultado_poisson.grados_de_libertad}")
    print(f"   Nivel de significancia = {resultado_poisson.nivel_significancia}")
    print(f"   Cantidad de intervalos final = {resultado_poisson.cantidad_intervalos}")
    print(f"   Decisión: {'RECHAZAR H0' if resultado_poisson.rechazo_h0 else 'NO RECHAZAR H0'}")
    print(
        f"   Interpretación: Los datos {'NO SIGUEN' if resultado_poisson.rechazo_h0 else 'SÍ SIGUEN'} una distribución Poisson")

    print(f"\n▶ Matriz de intervalos (valores discretos):")
    print(f"{'   Intervalo':>10} {'FO':>8} {'FE':>8} {'(FO-FE)^2/FE':>15} {'Acum':>8}")
    print("-" * 70)
    for fila in resultado_poisson.matriz:
        if fila[0] == fila[1]:
            # Valor único
            print(f"   {fila[0]:>3.0f}      {fila[2]:>8.0f} {fila[3]:>8.2f} {fila[4]:>15.4f} {fila[5]:>8.4f}")
        else:
            # Rango de valores (después de combinar)
            print(f"   [{fila[0]:.0f} - {fila[1]:.0f}]   {fila[2]:>7.0f} {fila[3]:>8.2f} {fila[4]:>15.4f} {fila[5]:>8.4f}")
