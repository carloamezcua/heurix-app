# Heurix (`HX` · antes `StudyTracker`)

Espejo analítico contenerizado para el **aprendizaje profundo y el trabajo intelectual**: motor dual de tiempo (`Pomodoro → Flow` y `Cronómetro Libre`), captura conductual rápida ($< 15\text{ s}$), seguimiento adaptable por espacio (`Estudio: Materia → Tema` con modelo DSR de memoria, y `Trabajo: Proyecto → Tarea / Hito` con foco profundo/fragmentado y drenaje de energía $\Delta E$), índice de agencia e IA (`Nivel 0–3`), motor de XP ético con **Honestidad Protegida** y visualizaciones basadas en Munzner.

> **Versión actual (`dev`):** **`v1.2.0`** — Modo Trabajo (`HU-005`), Etiquetas (`HU-006`), Alembic (`HU-004`), Lanzador Linux (`HU-012`), Estabilización DSR/Zona Horaria (`HU-013`), Servicios backend + `ruff`/`mypy` (`HU-009`), Frontend modular offline (`HU-014`) y **Deuda Cognitiva e Intención de IA en Estudio (`HU-008`)**.
>
> **Entregables del proyecto:**
> - **Video de presentación y demo en vivo:** [Ver en YouTube](https://www.youtube.com/watch?v=RKhZ4_klMK4)
> - **Informe técnico (PDF):** [`entregables/informe/informe_studytracker.pdf`](entregables/informe/informe_studytracker.pdf)
> - **Presentación (PDF):** [`entregables/presentacion/presentacion_studytracker.pdf`](entregables/presentacion/presentacion_studytracker.pdf)
>
> **Documentación del proyecto:**
> - **Fase I (`v1.0.0` — Núcleo Analítico y Motor de Estudio):** [`docs/GUIA_DESARROLLO.md`](docs/GUIA_DESARROLLO.md)
> - **Fase II (`v2.0.0` — Gamificación Ética, Cofres, Avatar y Laboratorio):** [`docs/GUIA_DESARROLLO_V2.md`](docs/GUIA_DESARROLLO_V2.md)
> - **Backlog y hoja de ruta viva:** [`docs/BACKLOG.md`](docs/BACKLOG.md)
> - **Fundamento Científico — Estudio:** [`docs/CONTEXTO_FUENTES.md`](docs/CONTEXTO_FUENTES.md)
> - **Fundamento Científico — Trabajo intelectual, Energía e IA:** [`docs/CONTEXTO_FUENTES_TRABAJO.md`](docs/CONTEXTO_FUENTES_TRABAJO.md)
> - **Decisión de Rebranding (`Heurix` / `HX`):** [`docs/DECISION_REBRANDING.md`](docs/DECISION_REBRANDING.md)
> - **Decisión de arquitectura y migración desde `study-tracker`:** [`docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`](docs/DECISION_ARQUITECTURA_Y_MIGRACION.md)

---

## Principios del Espejo Analítico Visual

1. **Sin coaching intrusivo (*Human-in-the-Loop*):** Las 5 visualizaciones muestran franjas y líneas de referencia científicas (`65%–90%` Ventana Óptima, `60%–75%` esfuerzo productivo, `60%` meta *Brain-First*) para que el usuario descubra sus propios patrones sin regaños textuales.
2. **Candado Anti-Trampa:** Reportar olvido, fricción o uso de IA `Nivel 3` jamás penaliza la **XP de Avatar** (hábito y honestidad), mientras la **XP de Maestría** refleja el aprendizaje consolidado real y aplica un factor *anti-cramming*.
3. **Captura `< 15 s` sin fricción:** Preparación rápida con micro-chequeo condicional de 30 s (solo en `Escuela` y `Certificación` con $\Delta t \ge 1\text{ día}$), creación de temas en línea, chips táctiles y divulgación progresiva al cerrar el temporizador.

---

## Arquitectura del sistema

```mermaid
flowchart LR
    USER["Usuario (Navegador Web)"]

    subgraph DOCKER["Docker Compose (Red Interna)"]
        subgraph APP["Contenedor: app (Python 3.12 + FastAPI)"]
            UI["Frontend Modular Tokyo Night<br/>(HTML / Tailwind / ES Modules / Chart.js)"]
            API["API REST<br/>(subjects, topics, sessions, tags, analytics)"]
            SRV["Servicios y Reloj Local<br/>(recalculation, time_utils)"]
            SCH["Contratos Pydantic v2<br/>(app/schemas.py)"]
            DOM["Dominio Puro<br/>(app/domain.py)"]
            ORM["Persistencia ORM + Alembic<br/>(SQLAlchemy 2.0)"]
        end

        subgraph DB["Contenedor: db (PostgreSQL 16)"]
            PG[("studytracker_db<br/>6 tablas + JSONB + CHECK")]
        end

        VOL[("Volumen Docker<br/>studytracker_pgdata")]
    end

    USER <-->|"HTTP :8080"| UI
    UI <-->|"fetch /api/*"| API
    API --> SCH
    API --> SRV
    SRV --> DOM
    API --> DOM
    API --> ORM
    SRV --> ORM
    ORM <-->|"TCP :5432 (psycopg v3)"| PG
    PG <-->|"Persistencia"| VOL
```

### Stack tecnológico

- **Contenedores:** Docker y Docker Compose (healthchecks encadenados `db` → `app` y volumen persistente `studytracker_pgdata`)
- **Base de datos:** PostgreSQL 16 (`16-alpine`, esquema normalizado de 6 tablas gestionado con **Alembic** + `JSONB` + `CHECK constraints` + índices)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, `psycopg` v3, Pydantic v2, `zoneinfo`/`tzdata` (`APP_TIMEZONE`) y Uvicorn
- **Frontend:** HTML5, Tailwind CSS precompilado offline (`tailwind.generated.css` + tokens Tokyo Night sin `!important`), JavaScript modular ES (`state.js`, `api.js`, `timer.js`, `charts.js`, `dashboard.js`, `sessions-view.js`, `catalog-view.js`, `modals.js`, `app.js`) y Chart.js 4.4.7 local (`vendor/`) — **cero dependencias de CDNs en runtime**
- **Pruebas y CI:** `pytest`, `httpx`, `ruff`, `mypy` y GitHub Actions (65 pruebas: 46 unitarias de dominio/arquitectura + 19 de integración aisladas con `SAVEPOINT` en PostgreSQL + `alembic check`)

---

## Inicio rápido (3 pasos)

### 1. Configurar variables de entorno

```bash
cp .env.example .env
```

### 2. Construir y levantar los contenedores

```bash
docker compose up -d --build
```

Al primer arranque con `AUTO_SEED=true`, la aplicación crea las tablas y carga automáticamente un conjunto híbrido de muestra (**9 materias, 22 temas y 96 sesiones** a lo largo de 8 semanas: **41 sesiones reales** migradas del historial anterior + **55 sesiones sintéticas calibradas** a esos patrones). La carga es **idempotente**: reiniciar los contenedores nunca duplica filas.

### 3. Abrir la aplicación

- **Interfaz Web (Espejo Analítico Visual):** `http://localhost:8080`
- **Documentación interactiva Swagger (OpenAPI):** `http://localhost:8080/docs`
- **Verificación de salud y PostgreSQL:** `http://localhost:8080/api/health`

---

## Resumen de endpoints REST

| Recurso | Rutas principales | Descripción |
| :--- | :--- | :--- |
| **Salud** | `GET /api/health` | Verifica API, versión activa y conexión real (`SELECT 1`) a PostgreSQL. |
| **Materias** | `GET/POST /api/subjects`, `GET/PUT/DELETE /api/subjects/{id}` | CRUD de materias/proyectos con horas consolidadas y Tasa *Brain-First*. |
| **Temas** | `GET/POST /api/topics`, `GET/PUT/DELETE /api/topics/{id}` | CRUD con métricas DSR en vivo y prevención de ciclos jerárquicos. |
| **Recuerdo y Fusión** | `GET /api/topics/{id}/recall-status`, `POST /api/topics/{id}/merge` | Micro-chequeo condicional de 30 s y fusión transaccional ACID con alias. |
| **Sesiones** | `GET/POST /api/sessions`, `GET/PUT/DELETE /api/sessions/{id}` | Registro atómico con recálculo cronológico de secuencia diaria, DSR y Transferencia Aplicada (`+40 XP`). |
| **Etiquetas** | `GET/POST /api/tags`, `DELETE /api/tags/{id}` | Catálogo de etiquetas transversales `#tags` con normalización de slugs y conteo por frecuencia. |
| **Preview y CSV** | `POST /api/sessions/preview`, `GET /api/sessions/export/csv` | Previsualización en vivo de Doble XP y descarga CSV UTF-8 con BOM para Excel. |
| **Analítica** | `GET /api/analytics/summary` | KPIs globales + series adaptativas de Estudio y Trabajo (incluyendo Fragmentación y Saturación Diaria) filtrables por modo y `#tag`. |

---

## Comandos útiles de operación y pruebas

```bash
# Ejecutar toda la suite de pruebas (65 pruebas: dominio/arquitectura + integración PostgreSQL)
docker compose exec app pytest -v

# Recompilar Tailwind CSS offline tras modificar clases HTML/JS
./scripts/build-css.sh

# Verificar integridad de migraciones Alembic (cero drift contra modelos ORM)
docker compose exec app alembic check

# Ver logs de la aplicación en vivo
docker compose logs -f app

# Inspeccionar tablas y conteos directamente en PostgreSQL
docker compose exec db psql -U studytracker -d studytracker_db -c "\dt"
docker compose exec db psql -U studytracker -d studytracker_db -c "SELECT (SELECT count(*) FROM subjects) AS subjects, (SELECT count(*) FROM topics) AS topics, (SELECT count(*) FROM study_sessions) AS sessions;"

# Verificar persistencia (destruye contenedores pero conserva el volumen de datos)
docker compose down && docker compose up -d

# Reiniciar desde cero (elimina el volumen de PostgreSQL y vuelve a ejecutar el seed)
docker compose down -v && docker compose up -d --build
```

### Lanzador de escritorio en Linux (GNOME / Dock)

Para abrir la instancia estable en un clic desde el menú de aplicaciones o el Dock (levantando los contenedores bajo demanda solo cuando están apagados):

```bash
./scripts/desktop/install-desktop-launcher.sh
```

- Instala el icono oficial `HX` en `~/.local/share/icons/hicolor/`, el script `~/.local/bin/heurix-launch` y el acceso directo `~/.local/share/applications/heurix.desktop` (sin `sudo`).
- Incluye la acción de clic derecho **"Detener Heurix (liberar RAM)"** para ejecutar `docker compose stop` sin abrir la terminal.
- Para desinstalar: `./scripts/desktop/install-desktop-launcher.sh --uninstall`.

---

## Estructura del repositorio

```text
heurix-app/
├── .github/workflows/ci.yml     # CI: Alembic check, pytest sobre PostgreSQL 16 y bash -n
├── .env.example                 # Plantilla pública de variables de entorno (incluye APP_TIMEZONE)
├── .gitignore                   # Exclusiones de Git (.env, .venv/, context/)
├── .dockerignore                # Exclusiones de imagen Docker
├── Dockerfile                   # Imagen Python 3.12-slim optimizada por capas
├── docker-compose.yml           # Orquestación app + db + volumen + healthchecks
├── alembic.ini                  # Configuración de migraciones Alembic
├── alembic/versions/            # Migraciones versionadas (0001..0004)
├── pyproject.toml               # Configuración de Ruff (lint/isort) y Mypy
├── requirements.txt             # Dependencias Python de runtime con versiones fijadas
├── requirements-dev.txt         # Herramientas de calidad estática (ruff, mypy)
├── scripts/desktop/             # Lanzador bajo demanda Linux (HX en Dock) e instalador
├── docs/
│   ├── BACKLOG.md               # Backlog priorizado e historial de decisiones
│   ├── CONTEXTO_FUENTES.md      # Evidencia científica (Estudio)
│   ├── CONTEXTO_FUENTES_TRABAJO.md # Evidencia científica (Trabajo, Energía e IA)
│   ├── DECISION_REBRANDING.md   # Identidad oficial Heurix (HX)
│   ├── GUIA_DESARROLLO.md       # Guía paso a paso (Fase I: v1.0.0)
│   └── GUIA_DESARROLLO_V2.md    # Guía de expansión (Fase II: v2.0.0)
├── data/
│   └── seed_example.json        # Conjunto realista de muestra multicontexto
├── app/
│   ├── config.py                # APP_NAME, APP_VERSION y pydantic-settings (APP_TIMEZONE)
│   ├── database.py              # Engine SQLAlchemy, SessionLocal, Base y get_db()
│   ├── migrations.py            # Arranque seguro de Alembic con stamp para bases v1.0
│   ├── time_utils.py            # Reloj local y conversión determinista a TIMESTAMPTZ
│   ├── domain.py                # Reglas puras (DSR, Trabajo, Tags, Doble XP)
│   ├── models.py                # ORM: Subject, Topic, StudySession, SessionAppliedTopic, Tag, SessionTag
│   ├── schemas.py               # Contratos Pydantic v2 (entrada, salida y analítica)
│   ├── seed.py                  # Cargador inicial idempotente vía app/domain.py
│   ├── main.py                  # FastAPI, lifespan, /api/health, favicon, routers y estáticos
│   ├── services/
│   │   ├── exceptions.py        # Excepciones de negocio independientes de HTTP
│   │   ├── recalculation.py     # Recálculo cronológico determinista de DSR, XP y días
│   │   ├── topic_service.py     # Lógica de temas, DSR en vivo, ciclos sin N+1 y fusión ACID
│   │   ├── session_service.py   # CRUD, filtros, paginación, preview y exportación CSV
│   │   └── analytics_service.py # Motor analítico modular para /api/analytics/summary
│   ├── routers/
│   │   ├── subjects.py          # /api/subjects
│   │   ├── topics.py            # /api/topics (+ recall-status y merge)
│   │   ├── sessions.py          # /api/sessions (+ preview y export/csv)
│   │   ├── tags.py              # /api/tags
│   │   └── analytics.py         # /api/analytics/summary
│   └── static/
│       ├── index.html           # Interfaz modular offline (sin CDNs externos)
│       ├── img/                 # Icono oficial HX y favicon
│       ├── vendor/              # Chart.js 4.4.7 empaquetado localmente
│       ├── css/
│       │   ├── tailwind.generated.css # Utilidades Tailwind compiladas offline
│       │   └── styles.css       # Tema Tokyo Night por tokens CSS (sin !important)
│       └── js/
│           ├── state.js         # Estado global, catálogos y utilidades DOM
│           ├── api.js           # Cliente HTTP centralizado (con AbortController)
│           ├── timer.js         # Motor dual Pomodoro -> Flow y Cronómetro Libre
│           ├── charts.js        # Visualizaciones Munzner (Estudio + Trabajo) con Chart.js
│           ├── dashboard.js     # Filtros globales, KPIs, Dashboard e insights del backend
│           ├── sessions-view.js # Tabla filtrable de sesiones
│           ├── catalog-view.js  # Catálogo de Materias/Proyectos y Temas/Hitos
│           ├── modals.js        # 5 modales (Pre/Post-sesión, Materia, Tema, Fusión)
│           └── app.js           # Orquestador ligero de inicialización y eventos
└── tests/
    ├── test_domain.py           # 46 pruebas unitarias del dominio puro y límites de capas
    └── test_api.py              # 19 pruebas de integración aisladas en PostgreSQL
```

## Convenciones del repositorio

- **Commits:** Conventional Commits en español (`feat`, `fix`, `build`, `chore`, `docs`, `test`, `refactor`, `style`).
- **Versionado:** Semantic Versioning por hitos ejecutables (`v0.1.0` → `v0.2.0` → `v0.3.0` → `v0.4.0` → `v1.0.0` → `v2.0.0`).
