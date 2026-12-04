import json
import logging
import os
import uuid

import redis
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.servicios.exportador import exportar_numeros
from app.servicios.variables_aleatorias_con_pruebas import (
    Argumentos,
    generar_variables_aleatorias_con_pruebas,
)

bp = Blueprint('main', __name__)

# Configuración de logging para producción
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Conexión a Redis para producción (Cae de vuelta a local si no se configura la variable de entorno)
REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
redis_client = redis.from_url(REDIS_URL)

DATA_EXPIRATION_TIME = 3600  # 1 hora en segundos


def _parse_float(raw_value, field_label):
    if raw_value is None or not str(raw_value).strip():
        raise ValueError(f'El parámetro "{field_label}" es requerido.')
    try:
        return float(raw_value)
    except ValueError as exc:
        raise ValueError(f'El parámetro "{field_label}" debe ser un número válido.') from exc


def _parse_int(raw_value, field_label):
    if raw_value is None or not str(raw_value).strip():
        raise ValueError(f'El parámetro "{field_label}" es requerido.')
    try:
        val = float(raw_value)
        if not val.is_integer():
            raise ValueError(f'El parámetro "{field_label}" debe ser un número entero.')
        return int(val)
    except ValueError as exc:
        raise ValueError(f'El parámetro "{field_label}" debe ser un número entero válido.') from exc


@bp.route('/')
def index():
    return render_template('index.html')


@bp.route('/generate', methods=['POST'])
def generate():
    tipo_de_distribucion = request.form.get('tipo_de_distribucion')
    if not tipo_de_distribucion:
        flash('Debe seleccionar un tipo de distribución', 'danger')
        return redirect(url_for('main.index'))

    # Validar y convertir nivel de significancia
    nivel_significancia_str = request.form.get('nivel_significancia')
    if not nivel_significancia_str:
        flash('El nivel de significancia es requerido', 'danger')
        return redirect(url_for('main.index'))
    try:
        nivel_significancia = float(nivel_significancia_str)
        if nivel_significancia <= 0 or nivel_significancia >= 1:
            flash('El nivel de significancia debe estar entre 0 y 1 (excluyendo los extremos)', 'danger')
            return redirect(url_for('main.index'))
    except ValueError:
        flash('El nivel de significancia debe ser un número válido', 'danger')
        return redirect(url_for('main.index'))

    # Validar y convertir cantidad de valores
    cantidad_str = request.form.get('cantidad')
    if not cantidad_str:
        flash('La cantidad de valores es requerida', 'danger')
        return redirect(url_for('main.index'))
    try:
        cantidad_de_valores = int(cantidad_str)
        if cantidad_de_valores <= 0:
            flash('La cantidad de valores debe ser mayor a 0', 'danger')
            return redirect(url_for('main.index'))
        if cantidad_de_valores > 1000000:
            flash('La cantidad de valores no puede ser mayor a 1,000,000', 'danger')
            return redirect(url_for('main.index'))
    except ValueError:
        flash('La cantidad de valores debe ser un número entero válido', 'danger')
        return redirect(url_for('main.index'))

    # Validar y convertir decimales a truncar
    decimales_str = request.form.get('decimales_truncar', '')
    try:
        if decimales_str and decimales_str.strip():
            decimales_truncar = int(decimales_str)
            if decimales_truncar < 0 or decimales_truncar > 16:
                flash('Los decimales a truncar deben estar entre 0 y 16', 'danger')
                return redirect(url_for('main.index'))
        else:
            decimales_truncar = 16
    except ValueError:
        flash('Los decimales a truncar deben ser un número entero válido', 'danger')
        return redirect(url_for('main.index'))

    a = request.form.get('a')
    b = request.form.get('b')
    media = request.form.get('media')
    desviacion = request.form.get('desviacion')
    param_1 = request.form.get('param_1')
    param_2 = request.form.get('param_2')
    parametros = {}

    try:
        if tipo_de_distribucion == 'uniforme':
            a_val = _parse_float(a, 'a')
            b_val = _parse_float(b, 'b')
            if a_val >= b_val:
                raise ValueError(f'Para la distribución uniforme, a ({a_val}) debe ser menor que b ({b_val})')
            parametros = {'a': a_val, 'b': b_val}

        elif tipo_de_distribucion == 'normal':
            media_val = _parse_float(media, 'media')
            desviacion_val = _parse_float(desviacion, 'desviación')
            if desviacion_val <= 0:
                raise ValueError(f'La desviación estándar debe ser mayor que 0 (valor ingresado: {desviacion_val})')
            parametros = {'media': media_val, 'desviacion_estandar': desviacion_val}

        elif tipo_de_distribucion in ('poisson', 'exponencial'):
            media_val = _parse_float(media, 'media')
            if media_val <= 0:
                raise ValueError(f'La media debe ser mayor que 0 (valor ingresado: {media_val})')
            parametros = {'media': media_val}

        elif tipo_de_distribucion == 'bernoulli':
            p_val = _parse_float(param_1, 'p')
            if not (0 <= p_val <= 1):
                raise ValueError('El parámetro "p" debe estar entre 0 y 1')
            parametros = {'p': p_val}

        elif tipo_de_distribucion == 'binomial':
            n_val = _parse_int(param_1, 'n')
            p_val = _parse_float(param_2, 'p')
            if n_val < 0:
                raise ValueError('El parámetro "n" debe ser mayor o igual a 0')
            if not (0 <= p_val <= 1):
                raise ValueError('El parámetro "p" debe estar entre 0 y 1')
            parametros = {'n': n_val, 'p': p_val}

        elif tipo_de_distribucion == 'geometrica':
            p_val = _parse_float(param_1, 'p')
            if not (0 < p_val <= 1):
                raise ValueError('El parámetro "p" debe estar en (0, 1]')
            parametros = {'p': p_val}

        elif tipo_de_distribucion == 'binomial_negativa':
            r_val = _parse_int(param_1, 'r')
            p_val = _parse_float(param_2, 'p')
            if r_val <= 0:
                raise ValueError('El parámetro "r" debe ser mayor que 0')
            if not (0 < p_val <= 1):
                raise ValueError('El parámetro "p" debe estar en (0, 1]')
            parametros = {'r': r_val, 'p': p_val}

        elif tipo_de_distribucion == 'beta':
            alpha_val = _parse_float(param_1, 'alpha')
            beta_val = _parse_float(param_2, 'beta')
            if alpha_val <= 0 or beta_val <= 0:
                raise ValueError('Los parámetros "alpha" y "beta" deben ser mayores que 0')
            parametros = {'alpha': alpha_val, 'beta': beta_val}

        elif tipo_de_distribucion == 'chi_cuadrado':
            k_val = _parse_int(param_1, 'k')
            if k_val <= 0:
                raise ValueError('Los grados de libertad "k" deben ser mayores que 0')
            parametros = {'k': k_val}

        elif tipo_de_distribucion == 't_student':
            df_val = _parse_int(param_1, 'df')
            if df_val <= 0:
                raise ValueError('Los grados de libertad "df" deben ser mayores que 0')
            parametros = {'df': df_val}

        elif tipo_de_distribucion == 'f':
            df1_val = _parse_int(param_1, 'df1')
            df2_val = _parse_int(param_2, 'df2')
            if df1_val <= 0 or df2_val <= 0:
                raise ValueError('Los grados de libertad "df1" y "df2" deben ser mayores que 0')
            parametros = {'df1': df1_val, 'df2': df2_val}

        elif tipo_de_distribucion == 'log_normal':
            mu_val = _parse_float(param_1, 'mu')
            sigma_val = _parse_float(param_2, 'sigma')
            if sigma_val <= 0:
                raise ValueError('El parámetro "sigma" debe ser mayor que 0')
            parametros = {'mu': mu_val, 'sigma': sigma_val}

        elif tipo_de_distribucion == 'weibull':
            forma_val = _parse_float(param_1, 'forma')
            escala_val = _parse_float(param_2, 'escala')
            if forma_val <= 0 or escala_val <= 0:
                raise ValueError('Los parámetros "forma" y "escala" deben ser mayores que 0')
            parametros = {'forma': forma_val, 'escala': escala_val}

        elif tipo_de_distribucion == 'gamma':
            shape_val = _parse_float(param_1, 'shape')
            scale_val = _parse_float(param_2, 'scale')
            if shape_val <= 0 or scale_val <= 0:
                raise ValueError('Los parámetros "shape" y "scale" deben ser mayores que 0')
            parametros = {'shape': shape_val, 'scale': scale_val}

        elif tipo_de_distribucion == 'pareto':
            escala_val = _parse_float(param_1, 'escala')
            forma_val = _parse_float(param_2, 'forma')
            if escala_val <= 0 or forma_val <= 0:
                raise ValueError('Los parámetros "escala" y "forma" deben ser mayores que 0')
            parametros = {'escala': escala_val, 'forma': forma_val}

        else:
            raise ValueError(f'Tipo de distribución no soportado: {tipo_de_distribucion}')

    except ValueError as e:
        flash(str(e), 'danger')
        return redirect(url_for('main.index'))

    args = Argumentos(
        distribucion=tipo_de_distribucion,
        nivel_de_significancia=nivel_significancia,
        cantidad_de_valores=cantidad_de_valores,
        decimales_truncar=decimales_truncar,
        parametros=parametros,
    )

    try:
        resultado = generar_variables_aleatorias_con_pruebas(args)

        request_id = str(uuid.uuid4())
        payload = json.dumps(resultado['numeros'])
        redis_client.set(f"numeros:{request_id}", payload, ex=DATA_EXPIRATION_TIME)

        if decimales_truncar < 16:
            numeros_mostrar = []
            for num in resultado['numeros'][:100]:
                if isinstance(num, float):
                    factor = 10 ** decimales_truncar
                    num_truncado = int(num * factor) / factor
                    numeros_mostrar.append(f"{num_truncado:.{decimales_truncar}f}")
                else:
                    numeros_mostrar.append(str(num))
        else:
            numeros_mostrar = [str(num) for num in resultado['numeros'][:100]]

        return render_template(
            'results.html',
            numeros=numeros_mostrar,
            request_id=request_id,
            es_serie_discreta=resultado['es_serie_discreta'],
            H0=resultado['H0'],
            tabla_chi_cuadrado=resultado['tabla_chi_cuadrado'],
            meta_datos_chi=resultado['meta_datos_chi'],
            meta_datos_ks=resultado['meta_datos_ks'],
            tabla_ks=resultado['tabla_ks'],
            intervalos=resultado.get('intervalos', []),
            frecuencias_observadas=resultado.get('frecuencias_observadas', []),
            frecuencias_esperadas=resultado.get('frecuencias_esperadas', []),
        )

    except ValueError as e:
        flash(str(e), 'danger')
        return redirect(url_for('main.index'))
    except Exception as e:
        logging.error(f"Error inesperado en generate: {e}")
        flash('Ocurrió un error inesperado. Por favor, intente nuevamente.', 'danger')
        return redirect(url_for('main.index'))


@bp.route('/download/<file_format>', methods=['POST'])
def download(file_format):
    request_id = request.form.get('request_id')

    if not request_id:
        flash("Solicitud inválida.", 'warning')
        return redirect(url_for('main.index'))

    raw_data = redis_client.get(f"numeros:{request_id}")

    if not raw_data:
        flash("No hay datos para descargar o la sesión ha expirado. Por favor, genere nuevos números.", 'warning')
        logging.warning(f"Intento de descarga de datos expirados o inexistentes para request_id: {request_id}")
        return redirect(url_for('main.index'))

    numeros = json.loads(raw_data)

    try:
        if file_format in ['csv', 'txt']:
            return exportar_numeros(
                numeros=numeros,
                formato=file_format,
                nombre_del_archivo='numeros_aleatorios',
                cabecera='Números Aleatorios',
            )
        else:
            flash("Formato de archivo no soportado. Use 'csv' o 'txt'.", 'danger')
            return redirect(url_for('main.index'))
    except Exception as e:
        logging.error(f"Error al descargar el archivo {file_format}: {e}")
        flash("Ocurrió un error al intentar descargar el archivo.", 'danger')
        return redirect(url_for('main.index'))


@bp.route('/health')
def health():
    try:
        redis_client.ping()
        return {'status': 'healthy', 'redis': 'connected'}, 200
    except Exception as e:
        return {'status': 'unhealthy', 'reason': f'Redis disconnected: {e}'}, 500
