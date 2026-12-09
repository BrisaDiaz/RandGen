
# RandGen — Random Variable Generator & Statistical Tests

**RandGen** is a web application built with **Flask** and containerized with
**Docker Compose** + **Redis**. It generates samples from random variables,
evaluates their goodness of fit using **Kolmogorov-Smirnov** and **Chi-Square**
tests, visualizes the results in an interactive histogram, and lets you export
the generated values as **CSV** or **TXT**.

> Designed for teaching, exploratory analysis, and demonstrating inferential
> statistics concepts through a simple web interface.

---

## ✨ Features

- **16 probability distributions** (11 continuous + 5 discrete) with a dynamic
  form, live shape preview, and parameter inputs.
- **Goodness-of-fit tests**:
  - **Kolmogorov-Smirnov** for continuous series (statistic, critical value,
    and verdict on H₀).
  - **Chi-Square** with automatic binning for expected frequencies < 5
    (degrees of freedom, critical value, and decision on H₀).
- **Visualization and exploration**:
  - SVG histogram comparing observed (OF) and expected (EF) frequencies.
  - Tabbed views for KS, Chi-Square, and a preview of the first 100 values.
- **Export and temporary caching**: the generated series is stored in **Redis**
  with a 1-hour expiry (`request_id`) and can be downloaded as CSV or TXT.

---

## 📊 Supported distributions

| Type | Distributions |
|---|---|
| **Continuous (11)** | Normal, Uniform, Exponential, Log-Normal, Weibull, Gamma, Beta, Pareto, Chi-Square, Student's t, Fisher's F |
| **Discrete (5)** | Bernoulli, Binomial, Poisson, Geometric, Negative Binomial |

---

## 🖼️ Screenshots

![Distribution selection](./docs/configuracion-distribucion.png)
![Distribution selection (Normal)](./docs/configuracion-distribucion-normal.png)
![Histogram](./docs/resultado-historigrama.png)
![Kolmogorov-Smirnov test](./docs/resultado-prueba-ks.png)
![Chi-Square test](./docs/resultado-prueba-chi-cuadrado.png)
![Generated sample](./docs/numeros-generados.png)

---

## 📋 Prerequisites

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)
- Git

---

## 🚀 Quick start with Docker Compose

1. Create your `.env` from the example:

   ```bash
   cp .env.example .env
   ```

   Set `SECRET_KEY` to a random value. For development, the rest of the
   example values work as-is.

2. Start the stack:

   ```bash
   docker compose up -d --build
   ```

3. Open <http://localhost:5000> in your browser.

4. Check the app and Redis health at <http://localhost:5000/health>.

---

## 🔧 Useful commands

```bash
docker compose ps                 # service status
docker compose logs -f            # live logs
docker compose restart web        # restart the app
docker compose exec web sh        # shell inside the container
docker compose down               # stop and remove
docker compose build --no-cache   # clean rebuild
```

---

## 📁 Project structure

```text
randgen/
├── app/
│   ├── __init__.py                          # Application factory (create_app)
│   ├── routes.py                            # Route definitions
│   ├── logica_de_negocio/                   # Distributions & statistical tests
│   │   ├── distribuciones.py
│   │   ├── generadores_aleatorios.py
│   │   └── pruebas_vondad_de_ajuste/
│   │       ├── prueba_chi_cuadrado.py
│   │       └── prueba_ks.py
│   ├── servicios/                           # Validation, generation, export
│   │   ├── exportador.py
│   │   └── variables_aleatorias_con_pruebas.py
│   ├── utilidades/                          # Helpers (factorial, prime numbers)
│   │   ├── factorial.py
│   │   └── numero_primo.py
│   ├── templates/                           # Jinja2 HTML
│   │   ├── index.html
│   │   └── results.html
│   └── static/                              # JS, images and assets
│       ├── js/resultados.js
│       └── randgen-logo.png
├── docs/                                    # Documentation and screenshots
│   ├── configuracion-distribucion.png
│   ├── configuracion-distribucion-normal.png
│   ├── numeros-generados.png
│   ├── resultado-historigrama.png
│   ├── resultado-prueba-chi-cuadrado.png
│   └── resultado-prueba-ks.png
├── tests/                                   # pytest (unit + integration)
├── Dockerfile                               # Multi-stage build
├── docker-compose.yml                       # Development stack
├── requirements.txt                         # Python dependencies
└── run.py                                   # Local entrypoint (not for production)
```

---

## 🧪 Tests and code quality

```bash
pytest                       # tests
ruff check .                 # lint
mypy app/                    # type checking
pre-commit run --all-files   # all hooks at once
```

---

## 🔒 Security and deployment

- **Never commit `.env` or real secrets to the repository.**
- **CSRF** enabled on POST forms; **rate limiting** (10 gen/min, 30
  downloads/min per IP).
- Security headers (CSP, HSTS) via Flask-Talisman.
- JSON logs with correlation ID (`X-Request-ID`).
- API errors with a consistent shape (`error.code`, `error.message`,
  `request_id`).

---

## 🐛 Troubleshooting

- **Redis connection error on `/health`**: make sure the `cache` service is
  running (`docker compose ps`) and that `REDIS_URL` points to the right
  hostname (`cache` inside Docker, `localhost` outside).
- **Changes not reflected or stale dependencies**:
  `docker compose build --no-cache && docker compose up -d`.
- **CSV/TXT download fails**: the Redis key expires after one hour
  (`DATA_EXPIRATION_TIME = 3600`); regenerate the sample.

---

## 🤝 Contributing

Commit conventions (Conventional Commits), hooks, and PR flow:
[`CONTRIBUTING.md`](CONTRIBUTING.md).
