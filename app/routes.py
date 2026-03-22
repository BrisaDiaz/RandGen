from app.servicios.variables_aleatorias_con_pruebas import generar_variables_aleatorias_con_pruebas, Argumentos
from app.servicios.exportador import exportar_numeros
from flask import Blueprint, render_template, request, send_file, flash, redirect, url_for
import uuid
import time
import logging
import threading
import os

bp = Blueprint('main', __name__)

# Almacenamiento temporal para los números generados
temp_data_store = {}
DATA_EXPIRATION_TIME = 3600  # 1 hora en segundos

# Configuración de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Función para limpiar datos temporales antiguos
def cleanup_temp_data():
    """Elimina datos antiguos del almacenamiento temporal."""
    while True:
        current_time = time.time()
        keys_to_delete = [
            request_id for request_id, data in temp_data_store.items()
            if current_time - data['timestamp'] > DATA_EXPIRATION_TIME
        ]
        for key in keys_to_delete:
            del temp_data_store[key]
            logging.info(f"Datos temporales para request_id {key} eliminados.")
        time.sleep(300)  # Ejecuta la limpieza cada 5 minutos

# Inicia el hilo de limpieza al importar el blueprint
cleanup_thread = threading.Thread(target=cleanup_temp_data, daemon=True)
cleanup_thread.start()

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/generate', methods=['POST'])
def generate():
    # Obtener valores del formulario
    tipo_de_distribucion = request.form.get('tipo_de_distribucion')
    
    # Validar que el tipo de distribución no sea nulo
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
            decimales_truncar = 16  # Valor por defecto: máxima precisión
    except ValueError:
        flash('Los decimales a truncar deben ser un número entero válido', 'danger')
        return redirect(url_for('main.index'))
    
    # Obtener parámetros según la distribución
    a = request.form.get('a')
    b = request.form.get('b')
    media = request.form.get('media')
    desviacion = request.form.get('desviacion')
    parametros = {}

    # Validar y convertir parámetros según el tipo de distribución
    if tipo_de_distribucion == 'uniforme':
        # Validar que a y b no sean nulos
        if not a or not a.strip() or not b or not b.strip():
            flash('Los parámetros "a" y "b" son requeridos para la distribución uniforme', 'danger')
            return redirect(url_for('main.index'))
        
        try:
            a_val = float(a)
            b_val = float(b)
            
            # Validar que a < b
            if a_val >= b_val:
                flash(f'Para la distribución uniforme, a ({a_val}) debe ser menor que b ({b_val})', 'danger')
                return redirect(url_for('main.index'))
            
            parametros['a'] = a_val
            parametros['b'] = b_val
        except ValueError:
            flash('Los parámetros "a" y "b" deben ser números válidos', 'danger')
            return redirect(url_for('main.index'))
            
    elif tipo_de_distribucion == 'normal':
        # Validar que media y desviacion no sean nulos
        if not media or not media.strip() or not desviacion or not desviacion.strip():
            flash('Los parámetros "media" y "desviación" son requeridos para la distribución normal', 'danger')
            return redirect(url_for('main.index'))
        
        try:
            media_val = float(media)
            desviacion_val = float(desviacion)
            
            # Validar que desviación sea positiva
            if desviacion_val <= 0:
                flash(f'La desviación estándar debe ser mayor que 0 (valor ingresado: {desviacion_val})', 'danger')
                return redirect(url_for('main.index'))
            
            parametros['media'] = media_val
            parametros['desviacion_estandar'] = desviacion_val
        except ValueError:
            flash('Los parámetros "media" y "desviación" deben ser números válidos', 'danger')
            return redirect(url_for('main.index'))
    
    elif tipo_de_distribucion == 'poisson':
        # Validar que media no sea nulo
        if not media or not media.strip():
            flash('El parámetro "media" es requerido para la distribución de Poisson', 'danger')
            return redirect(url_for('main.index'))
        
        try:
            media_val = float(media)
            
            # Validar que media sea positiva
            if media_val <= 0:
                flash(f'La media debe ser mayor que 0 para la distribución de Poisson (valor ingresado: {media_val})', 'danger')
                return redirect(url_for('main.index'))
            
            parametros['media'] = media_val
        except ValueError:
            flash('El parámetro "media" debe ser un número válido', 'danger')
            return redirect(url_for('main.index'))
    
    elif tipo_de_distribucion == 'exponencial':
        # Validar que media no sea nulo
        if not media or not media.strip():
            flash('El parámetro "media" es requerido para la distribución exponencial', 'danger')
            return redirect(url_for('main.index'))
        
        try:
            media_val = float(media)
            
            # Validar que media sea positiva
            if media_val <= 0:
                flash(f'La media debe ser mayor que 0 para la distribución exponencial (valor ingresado: {media_val})', 'danger')
                return redirect(url_for('main.index'))
            
            parametros['media'] = media_val
        except ValueError:
            flash('El parámetro "media" debe ser un número válido', 'danger')
            return redirect(url_for('main.index'))
    else:
        flash(f'Tipo de distribución no soportado: {tipo_de_distribucion}', 'danger')
        return redirect(url_for('main.index'))

    # Crear argumentos para la generación
    args = Argumentos(
        distribucion=tipo_de_distribucion,
        nivel_de_significancia=nivel_significancia,
        cantidad_de_valores=cantidad_de_valores,
        decimales_truncar=decimales_truncar,
        parametros=parametros
    )
    
    try:
        resultado = generar_variables_aleatorias_con_pruebas(args)
        
        # Generar un ID único para esta solicitud y almacenar los números temporalmente
        request_id = str(uuid.uuid4())
        temp_data_store[request_id] = {
            'numeros': resultado['numeros'],
            'timestamp': time.time()
        }
        
        # Formatear los primeros 100 números para mostrar (con los decimales especificados)
        if decimales_truncar < 16:
            numeros_mostrar = []
            for num in resultado['numeros'][:100]:
                if isinstance(num, float):
                    # Truncar en lugar de redondear
                    factor = 10 ** decimales_truncar
                    num_truncado = int(num * factor) / factor
                    numeros_mostrar.append(f"{num_truncado:.{decimales_truncar}f}")
                else:
                    numeros_mostrar.append(str(num))
        else:
            numeros_mostrar = [str(num) for num in resultado['numeros'][:100]]

        return render_template('results.html', 
                             numeros=numeros_mostrar,
                             request_id=request_id,
                             es_serie_discreta=resultado['es_serie_discreta'],
                             H0=resultado['H0'],
                             histograma=resultado['histograma'],
                             tabla_chi_cuadrado=resultado['tabla_chi_cuadrado'],
                             meta_datos_chi=resultado['meta_datos_chi'],
                             meta_datos_ks=resultado['meta_datos_ks'],
                             tabla_ks=resultado['tabla_ks']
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
    # Obtener el ID de la solicitud desde el formulario
    request_id = request.form.get('request_id')
    
    # Verificar si el ID es válido y si los datos existen
    if not request_id or request_id not in temp_data_store:
        flash("No hay datos para descargar o la sesión ha expirado. Por favor, genere nuevos números.", 'warning')
        logging.warning(f"Intento de descarga de datos expirados o inexistentes para request_id: {request_id}")
        return redirect(url_for('main.index'))
    
    # Recuperar los números y la preferencia de decimales
    data = temp_data_store[request_id]
    numeros = data['numeros']
    
    try:
        if file_format == 'csv':
            return exportar_numeros(
                numeros=numeros,
                formato='csv',
                nombre_del_archivo='numeros_aleatorios',
                cabecera='Números Aleatorios',
            )
        elif file_format == 'txt':
            return exportar_numeros(
                numeros=numeros,
                formato='txt',
                nombre_del_archivo='numeros_aleatorios',
                cabecera='Números Aleatorios',
            )
        else:
            flash("Formato de archivo no soportado. Use 'csv' o 'txt'.", 'danger')
            logging.warning(f"Intento de descarga con formato no soportado: {file_format}")
            return redirect(url_for('main.index'))
    except Exception as e:
        logging.error(f"Error al descargar el archivo {file_format}: {e}")
        flash("Ocurrió un error al intentar descargar el archivo.", 'danger')
        return redirect(url_for('main.index'))

@bp.route('/health')
def health():
    return {'status': 'healthy'}, 200