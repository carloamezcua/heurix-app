# studytracker-app

Aplicación web contenerizada para el registro y análisis de sesiones de estudio basada en ciencia cognitiva: motor dual de tiempo (`Pomodoro → Flow` y `Cronómetro Libre`), captura conductual ultra-rápida ($< 15\text{ s}$), jerarquía flexible de 3 niveles (`Contexto → Materia/Proyecto → Tema`), índice de agencia e IA (`Nivel 0–3`), modelo DSR simplificado de memoria y un **Espejo Analítico Visual** con 5 visualizaciones basadas en Munzner.

> **Estado del proyecto:** Fase 3 completada (**`v0.2.0`** — dominio puro probado con 37+ pruebas unitarias y esquema relacional de 3 niveles en PostgreSQL 16 con `GET /api/health` conectado).  
> **Documentación del proyecto:**
> - **Fase I (`v1.0.0` — Núcleo Analítico y Motor de Estudio):** [`docs/GUIA_DESARROLLO.md`](docs/GUIA_DESARROLLO.md)
> - **Fase II (`v2.0.0` — Gamificación Ética, Cofres, Avatar y Laboratorio):** [`docs/GUIA_DESARROLLO_V2.md`](docs/GUIA_DESARROLLO_V2.md)
> - **Fundamento Científico y Banco de Referencias:** [`docs/CONTEXTO_FUENTES.md`](docs/CONTEXTO_FUENTES.md)

## Stack tecnológico

- **Contenedores:** Docker y Docker Compose
- **Base de datos:** PostgreSQL 16 (`16-alpine`, esquema relacional normalizado + `JSONB`)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, `psycopg` v3, Pydantic v2 y Uvicorn
- **Frontend:** HTML5, Tailwind CSS, JavaScript (ES Modules) y Chart.js
- **Pruebas:** `pytest` y `httpx`

## Estructura actual del repositorio

```text
studytracker-app/
├── .env.example                  # Plantilla pública de variables de entorno
├── .gitignore                    # Exclusiones de Git (incluye .env, .venv/ y context/)
├── .dockerignore                 # Exclusiones de imagen Docker
├── Dockerfile                    # Imagen Python 3.12-slim optimizada por capas
├── docker-compose.yml            # Orquestación app + db + volumen + healthchecks
├── requirements.txt              # Dependencias Python con versiones fijadas
├── docs/
│   ├── CONTEXTO_FUENTES.md       # Evidencia científica y referencias
│   ├── GUIA_DESARROLLO.md        # Guía paso a paso (Fase I: v1.0.0)
│   └── GUIA_DESARROLLO_V2.md     # Guía paso a paso (Fase II: v2.0.0)
├── app/
│   ├── config.py                 # APP_VERSION (0.2.0) y configuración pydantic-settings
│   ├── database.py               # Engine SQLAlchemy, SessionLocal, Base y get_db()
│   ├── domain.py                 # Dominio puro (DSR, secuencia, capas, Doble XP y niveles)
│   ├── models.py                 # ORM: Subject, Topic, StudySession, SessionAppliedTopic
│   ├── main.py                   # Punto de entrada FastAPI (lifespan y /api/health)
│   ├── routers/                  # Endpoints REST (Fase 4)
│   └── static/                   # Interfaz web modular (HTML, CSS, JS)
├── data/                         # Datos de muestra para carga inicial (seed)
└── tests/
    └── test_domain.py            # Pruebas unitarias de la capa de dominio pura
```

## Inicio rápido

### 1. Variables de entorno

Copia la plantilla para crear tu archivo local `.env` (ignorado por Git):

```bash
cp .env.example .env
```

### 2. Levantar la infraestructura con Docker Compose

```bash
docker compose up -d --build
```

Verifica el estado en `http://localhost:8000/api/health` y la documentación interactiva en `http://localhost:8000/docs`.

### 3. Entorno Python local (opcional para editor y pruebas locales)

Con Miniconda o `venv` (Python 3.12):

```powershell
conda create -n studytracker python=3.12 -y
conda activate studytracker
pip install -r requirements.txt
```

## Convenciones del repositorio

- **Commits:** Conventional Commits en español (`feat`, `fix`, `build`, `chore`, `docs`, `test`, `refactor`, `style`).
- **Versionado:** Semantic Versioning por hitos ejecutables (`v0.1.0` → `v1.0.0` → `v2.0.0`), detallado en [`docs/GUIA_DESARROLLO.md`](docs/GUIA_DESARROLLO.md) y [`docs/GUIA_DESARROLLO_V2.md`](docs/GUIA_DESARROLLO_V2.md).
