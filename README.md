# Aplicación Flask con Docker

Esta es una aplicación Flask containerizada usando Docker, lista para desarrollo y producción.

## 📋 Prerrequisitos

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/) (opcional)
- Git (opcional)

## 🚀 Comandos para construir y ejecutar

### Construir la imagen

```bash
# Construir imagen
docker build -t flask-app .

# Verificar que se creó
docker images
```

### Ejecutar el contenedor

```bash
# Ejecutar contenedor
docker run -p 5000:5000 flask-app

# O en modo detached (background)
docker run -d -p 5000:5000 --name mi-flask flask-app

# Ver logs
docker logs mi-flask
```

### Usando Docker Compose

```bash
# Construir y ejecutar
docker-compose up

# En modo detached
docker-compose up -d

# Detener servicios
docker-compose down

# Reconstruir y ejecutar
docker-compose up --build
```

## 🛠️ Comandos útiles para gestión

```bash
# Listar contenedores en ejecución
docker ps

# Listar todos los contenedores (incluyendo detenidos)
docker ps -a

# Detener contenedor
docker stop mi-flask

# Eliminar contenedor
docker rm mi-flask

# Acceder al contenedor
docker exec -it mi-flask /bin/bash

# Ver logs en tiempo real
docker logs -f mi-flask

# Eliminar imágenes no utilizadas
docker image prune
```

## 📁 Estructura del proyecto

```
mi-app-flask/
├── app/
│   ├── __init__.py
│   ├── routes.py
│   ├── logica_de_negocio
│   ├── utilidades
│   └── templates/
│       └── index.html
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
└── run.py
```

## 🔧 Configuración

### Variables de entorno

Crea un archivo `.env` para configuración local:

```env
FLASK_ENV=development
```

### Puertos

- La aplicación corre en el puerto `5000` por defecto
- Accede vía: `http://localhost:5000`

## ✅ Verificar funcionamiento

1. Abre tu navegador y visita: `http://localhost:5000`
2. Prueba el endpoint de salud: `http://localhost:5000/health`

## 📝 Notas importantes

- En desarrollo, los cambios se reflejan automáticamente gracias al volumen montado
- No ejecutes como root en producción

## 🐛 Solución de problemas

Si encuentras errores:

```bash
# Reconstruir sin cache
docker build --no-cache -t flask-app .

# Ver logs de error
docker logs mi-flask

# Reiniciar contenedor
docker restart mi-flask
```
