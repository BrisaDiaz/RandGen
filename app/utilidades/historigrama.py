import matplotlib
matplotlib.use('Agg')  # Configura Matplotlib para trabajar en entornos sin interfaz gráfica.
import matplotlib.pyplot as plt
import numpy as np
import base64
import io

def crear_histograma_mixto(intervalos: list[str], frecuencias_observadas: list, frecuencias_esperadas: list) -> str:
    """Función para crear un histograma mixto con barras (FO) y línea (FE).
    
    Args:
        intervalos: Lista de etiquetas para las marcas de clase
        frecuencias_observadas: Lista de frecuencias observadas (para las barras)
        frecuencias_esperadas: Lista de frecuencias esperadas (para la línea)
    
    Returns:
        str: Imagen en formato base64 para incrustar en HTML
    """
    # Convertir a float para asegurar compatibilidad
    fo = [float(x) for x in frecuencias_observadas]
    fe = [float(x) for x in frecuencias_esperadas]
    
    # Configurar estilo y calidad
    plt.style.use('seaborn-v0_8-whitegrid')
    
    # Crear figura con tamaño adecuado y alta resolución
    fig, ax = plt.subplots(figsize=(16, 8), dpi=150)
    
    # Convertir intervalos a posiciones numéricas para el eje x
    x_pos = np.arange(len(intervalos))
    ancho_barra = 0.7
    
    # Gráfico de barras para frecuencias observadas
    barras = ax.bar(x_pos, fo, width=ancho_barra, 
                    color='#5842f4', alpha=0.7, 
                    label='Frecuencia Observada (FO)',
                    edgecolor='#2c3e50', linewidth=1.2,
                    zorder=1)  # zorder bajo para que esté detrás
    
    # Gráfico de línea para frecuencias esperadas
    linea = ax.plot(x_pos, fe, marker='o', 
            color='#e67e22', linewidth=3, 
            markersize=10, label='Frecuencia Esperada (FE)',
            markerfacecolor='white', markeredgewidth=2.5,
            markeredgecolor='#e67e22', zorder=2,  # zorder medio
            solid_capstyle='round', dash_capstyle='round')
    
    # Personalizar el gráfico
    ax.set_xlabel('Intervalos', fontsize=14, fontweight='500', labelpad=15)
    ax.set_ylabel('Frecuencia', fontsize=14, fontweight='500', labelpad=15)
    
    # Configurar eje X con las etiquetas de los intervalos
    ax.set_xticks(x_pos)
    ax.set_xticklabels(intervalos, rotation=45, ha='right', fontsize=11)
    ax.tick_params(axis='y', labelsize=11)
    
    # Añadir cuadrícula
    ax.grid(True, axis='y', alpha=0.25, linestyle='--', color='#95a5a6', linewidth=0.8)
    ax.set_axisbelow(True)
    
    # Añadir leyenda
    ax.legend(loc='upper right', fontsize=12, framealpha=0.9)
    
    # Añadir valores sobre las barras con mejor legibilidad
    if fo and fe:
        max_fo = max(fo)
        offset_superior = max_fo * 0.04  # Offset para etiquetas de FE (arriba)
        
        for i, (fo_val, fe_val) in enumerate(zip(fo, fe)):
            # Valor de FO en el MEDIO de la barra - con zorder alto para estar encima
            ax.text(i, fo_val / 2, f"{fo_val:.0f}", 
                    ha='center', va='center', fontsize=12, 
                    fontweight='bold', color='white',
                    bbox=dict(boxstyle='round,pad=0.3', 
                             facecolor='#2c3e50', alpha=0.7,
                             edgecolor='white', linewidth=1),
                    zorder=10)  # zorder alto para estar encima de todo
            
            # Valor de FE sobre el punto de la línea (arriba) - con zorder alto
            ax.text(i, fe_val + offset_superior, f'{fe_val:.2f}', 
                    ha='center', va='bottom', fontsize=11, 
                    fontweight='bold', color='#e67e22',
                    bbox=dict(boxstyle='round,pad=0.3', 
                             facecolor='white', alpha=0.9,  # Aumentado alpha para mejor visibilidad
                             edgecolor='#e67e22', linewidth=1.5),
                    zorder=10)  # zorder alto para estar encima de todo
    
    # Ajustar límites del eje Y con más espacio para las etiquetas de FE
    if fo and fe:
        y_max = max(max(fo), max(fe)) * 1.25
        ax.set_ylim(0, y_max)
    
    # Ajustar márgenes
    plt.tight_layout()
    
    # Guardar la imagen
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', dpi=200, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    buffer.seek(0)
    
    # Convertir a base64
    imagen_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()
    
    return imagen_base64


if __name__ == "__main__":
    fo = [15, 28, 45, 32, 18, 10]
    fe = [12.5, 25.3, 42.1, 35.7, 20.2, 8.9]
    intervalos = ['[0-1)', '[1-2)', '[2-3)', '[3-4)', '[4-5)', '[5-6)']
    
    print("Generando histograma mixto mejorado...")
    imagen_base64 = crear_histograma_mixto(intervalos, fo, fe)
    
    imagen_data = base64.b64decode(imagen_base64)
    with open('histograma_mixto_mejorado.png', 'wb') as f:
        f.write(imagen_data)
    print("Histograma guardado como 'histograma_mixto_mejorado.png'")