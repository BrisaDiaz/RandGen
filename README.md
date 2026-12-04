# RandGen — Generador de Variables Aleatorias y Pruebas Estadísticas

**RandGen** es una aplicación web desarrollada con **Flask** y containerizada con **Docker Compose** + **Redis** para generar muestras de variables aleatorias, evaluar su bondad de ajuste mediante pruebas estadísticas (**Kolmogorov-Smirnov** y **Chi-Cuadrado**), visualizar los resultados en un histograma interactivo y exportar los valores generados en formatos **CSV** o **TXT**.

---

## ✨ Características principales

* **16 distribuciones de probabilidad**: soporte para distribuciones continuas y discretas desde un formulario dinámico con vista previa de forma y parámetros.


* **Pruebas de bondad de ajuste**:
* **Kolmogorov-Smirnov (KS)**: compara distribuciones acumuladas observadas y teóricas en series continuas, calculando el estadístico KS, valor crítico y veredicto sobre $H_0$.


* **Chi-Cuadrado ($\chi^2$)**: evalúa frecuencias observadas (FO) y esperadas (FE) agrupando intervalos con $FE < 5$, grados de libertad, valor crítico y decisión sobre $H_0$.




* **Visualización y exploración**:
  * **Histograma de frecuencias**: gráfico SVG comparando FO (barras) y FE (curva).


  * **Tablas detalladas y vista previa**: inspección por pestañas de KS, Chi-Cuadrado y los primeros 100 números generados.




* **Exportación y caché temporal**: almacenamiento de la serie generada en **Redis** con expiración de 1 hora (`request_id`) para descargar los datos completos en **CSV** o **TXT**.



---

## 📊 Distribuciones soportadas

* **Continuas (11)**:
  * Normal $N(\mu, \sigma)$,
  * Uniforme $U(a, b)$,
  * Exponencial $\text{Exp}(\text{media})$,
  * Log-Normal $\text{LogN}(\mu, \sigma)$,
  * Weibull $W(k, \lambda)$,
  * Gamma $\Gamma(k, \theta)$,
  * Beta $\text{Beta}(\alpha, \beta)$,
  * Pareto $\text{Pareto}(x_m, \alpha)$,
  * Chi-Cuadrado $\chi^2(k)$,
  * t-Student $t(\text{df})$ y
  * F de Fisher $F(\text{df}_1, \text{df}_2)$.

* **Discretas (5)**:
  * Bernoulli $\text{Bern}(p)$,
  * Binomial $B(n, p)$,
  * Poisson $\text{Pois}(\lambda)$,
  * Geométrica $\text{Geo}(p)$ y
  * Binomial Negativa $\text{NB}(r, p)$.



---

## 🖼️ Capturas de la interfaz

### Selección de distribución

![Selección de distribución](./docs/configuracion-distribucion.png)
![Selección de distribución](./docs/configuracion-distribucion-normal.png)

### Histograma

![Histograma](./docs/configuracion-distribucion-normal.png)

### Pruebas KS y Chi-Cuadrado

![Pruebas KS](./docs/resultado-prueba-ks.png)
![Chi-Cuadrado](./docs/resultado-prueba-chi-cuadrado.png)

### Muestra

![Muestra](./docs/numeros-generados.png)

---

## 📋 Prerrequisitos

* [Docker](https://docs.docker.com/get-docker/)
* [Docker Compose](https://docs.docker.com/compose/install/)
* Git

---

## 🔧 Configuración y variables de entorno

Crea un archivo `.env` en la raíz del proyecto (no subas claves reales de producción al repositorio):

```env
FLASK_ENV=development
FLASK_APP=run.py
BASE_URL=randgen
SECRET_KEY=una-clave-secreta-muy-segura-y-unica

```

### Puertos y servicios en `docker-compose.yml`

* **`web` (`flask-app`)**: expone el puerto `5000` (`http://localhost:5000`), monta el directorio actual en `/app`, usa `REDIS_URL=redis://cache:6379/0` y arranca con `flask run` en `development` o con `gunicorn` en otros entornos.


* **`cache` (`flask-cache`)**: ejecuta `redis:7-alpine` en el puerto `6379` para almacenar temporalmente las muestras generadas.



---

## 🚀 Ejecución con Docker Compose

```bash
# Construir y levantar los servicios (web + redis) en segundo plano
docker compose up -d --build

# Ver logs en tiempo real
docker compose logs -f

# Detener y eliminar contenedores
docker compose down

```

### Verificar funcionamiento

1. Abre tu navegador en `http://localhost:5000`.


2. Verifica el estado de la aplicación y la conexión con Redis en `http://localhost:5000/health`.



---

## 🛠️ Comandos útiles de gestión

```bash
# Ver estado de los servicios del compose
docker compose ps

# Reiniciar solo el servicio web
docker compose restart web

# Entrar a una shell dentro del contenedor de Flask
docker compose exec web sh

# Limpiar imágenes huérfanas
docker image prune

```

---

## 📁 Estructura del proyecto

```text
randgen/
├── app/
│   ├── __init__.py
│   ├── routes.py
│   ├── logica_de_negocio/
│   │   ├── distribuciones.py
│   │   ├── generadores_aleatorios.py
│   │   └── pruebas_vondad_de_ajuste/
│   ├── servicios/
│   │   ├── exportador.py
│   │   └── variables_aleatorias_con_pruebas.py
│   ├── static/
│   │   └── js/
│   │       └── resultados.js
│   ├── templates/
│   │   ├── index.html
│   │   └── results.html
│   └── utilidades/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .env
└── run.py
```
---

## 🐛 Solución de problemas

* **Error de conexión a Redis en `/health`**: revisá que el servicio `cache` esté arriba con `docker compose ps` y que `REDIS_URL=redis://cache:6379/0` esté configurado en el servicio `web`.
* **Cambios no reflejados o dependencias desactualizadas**: reconstruí sin caché con `docker compose build --no-cache && docker compose up -d`.
* **Error al descargar CSV/TXT**: si pasó más de 1 hora desde la generación, la clave en Redis expira (`DATA_EXPIRATION_TIME = 3600`); volvé a generar la muestra.

