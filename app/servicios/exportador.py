import io
import csv
from flask import send_file
from typing import Optional, List, Union

def exportar_numeros(
    numeros: List[Union[float, int]], 
    formato: str, 
    nombre_del_archivo: Optional[str] = 'numeros', 
    cabecera: Optional[str] = 'Aleatorio'
):
    buffer = io.BytesIO()
    
    if formato == 'csv':
        # Usamos StringIO temporalmente para el escritor de CSV
        text_buffer = io.StringIO()
        writer = csv.writer(text_buffer)
        
        # Escribir cabecera y datos
        writer.writerow([cabecera])
        for num in numeros:
            writer.writerow([num])
        
        # Convertir el contenido de texto a bytes en el buffer principal
        buffer.write(text_buffer.getvalue().encode('utf-8'))
        mimetype = 'text/csv'
        extension = 'csv'

    elif formato == 'txt':
        txt_lines = []
        for num in numeros:
            val = f"{num}".rstrip('0').rstrip('.') if isinstance(num, float) else str(num)
            txt_lines.append(val)
        
        txt_content = f"{cabecera}\n" + "\n".join(txt_lines)
        buffer.write(txt_content.encode('utf-8'))
        mimetype = 'text/plain'
        extension = 'txt'
    
    else:
        raise ValueError("Formato no soportado. Use 'csv' o 'txt'.")

    buffer.seek(0)
    return send_file(
        buffer,
        mimetype=mimetype,
        as_attachment=True,
        download_name=f'{nombre_del_archivo}.{extension}'
    )