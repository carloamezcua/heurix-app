# Heurix (`HX` · antes `StudyTracker`)

Espejo analítico contenerizado para el **aprendizaje profundo y el trabajo intelectual**: motor dual de tiempo (`Pomodoro → Flow` y `Cronómetro Libre`), captura conductual rápida ($< 15\text{ s}$), seguimiento adaptable por espacio (`Estudio: Materia → Tema` con modelo DSR de memoria, y `Trabajo: Proyecto → Tarea / Hito` con foco profundo/fragmentado y drenaje de energía $\Delta E$), índice de agencia e IA (`Nivel 0–3`), motor de XP ético con **Honestidad Protegida** y visualizaciones basadas en Munzner.

> **Versión en desarrollo:** **`v1.1.0`** — Modo Trabajo (`HU-005`), migraciones con Alembic (`HU-004`) y rebranding visible a **Heurix (`HX`)** (`docs/DECISION_REBRANDING.md`).
>
> **Entregables del proyecto:**
> - **Video de presentación y demo en vivo:** [Ver en YouTube](https://www.youtube.com/watch?v=RKhZ4_klMK4)
> - **Informe técnico (PDF):** [`entregables/informe/informe_studytracker.pdf`](entregables/informe/informe_studytracker.pdf)
> - **Presentación (PDF):** [`entregables/presentacion/presentacion_studytracker.pdf`](entregables/presentacion/presentacion_studytracker.pdf)
>
> **Documentación del proyecto:**
> - **Fase I (`v1.0.0` — Núcleo Analítico y Motor de Estudio):** [`docs/GUIA_DESARROLLO.md`](docs/GUIA_DESARROLLO.md)
> - **Fase II (`v2.0.0` — Gamificación Ética, Cofres, Avatar y Laboratorio):** [`docs/GUIA_DESARROLLO_V2.md`](docs/GUIA_DESARROLLO_V2.md)
> - **Fundamento Científico y Banco de Referencias:** [`docs/CONTEXTO_FUENTES.md`](docs/CONTEXTO_FUENTES.md)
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
            API["API REST<br/>(subjects, topics, sessions, analytics)"]
            SCH["Contratos Pydantic v2<br/>(app/schemas.py)"]
            DOM["Dominio Puro<br/>(app/domain.py)"]
            ORM["Persistencia ORM<br/>(SQLAlchemy 2.0)"]
        end

        subgraph DB["Contenedor: db (PostgreSQL 16)"]
            PG[("studytracker_db<br/>4 tablas + JSONB + CHECK")]
        end

        VOL[("Volumen Docker<br/>studytracker_pgdata")]
    end

    USER <-->|"HTTP :8080"| UI
    UI <-->|"fetch /api/*"| API
    API --> SCH
    API --> DOM
    API --> ORM
    ORM <-->|"TCP :5432 (psycopg v3)"| PG
    PG <-->|"Persistencia"| VOL
```

### Stack tecnológico

- **Contenedores:** Docker y Docker Compose (healthchecks encadenados `db` → `app` y volumen persistente `studytracker_pgdata`)
- **Base de datos:** PostgreSQL 16 (`16-alpine`, esquema normalizado de 4 tablas + `JSONB` + `CHECK constraints` + índices)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, `psycopg` v3, Pydantic v2 y Uvicorn
- **Frontend:** HTML5, Tailwind CSS, JavaScript modular (`api.js`, `timer.js`, `charts.js`, `app.js`) y Chart.js
- **Pruebas:** `pytest` y `httpx` (40 unitarias de dominio + 7 de integración aisladas con `SAVEPOINT` en PostgreSQL)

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
| **Sesiones** | `GET/POST /api/sessions`, `GET/PUT/DELETE /api/sessions/{id}` | Registro atómico con secuencia diaria, DSR y Transferencia Aplicada (`+40 XP`). |
| **Preview y CSV** | `POST /api/sessions/preview`, `GET /api/sessions/export/csv` | Previsualización en vivo de Doble XP y descarga CSV UTF-8 con BOM para Excel. |
| **Analítica** | `GET /api/analytics/summary` | KPIs globales + las 5 series estructuradas del Dashboard + métricas de estrategia. |

---

## Comandos útiles de operación y pruebas

```bash
# Ejecutar toda la suite de pruebas (47 pruebas: dominio + integración PostgreSQL)
docker compose exec app pytest -v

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
studytracker-app/
├── .env.example                 # Plantilla pública de variables de entorno
├── .gitignore                   # Exclusiones de Git (.env, .venv/, context/)
├── .dockerignore                # Exclusiones de imagen Docker
├── Dockerfile                   # Imagen Python 3.12-slim optimizada por capas
├── docker-compose.yml           # Orquestación app + db + volumen + healthchecks
├── requirements.txt             # Dependencias Python con versiones fijadas
├── docs/
│   ├── CONTEXTO_FUENTES.md      # Evidencia científica y referencias
│   ├── GUIA_DESARROLLO.md       # Guía paso a paso (Fase I: v1.0.0)
│   └── GUIA_DESARROLLO_V2.md    # Guía de expansión (Fase II: v2.0.0)
├── data/
│   └── seed_example.json        # Conjunto realista de muestra (fechas relativas)
├── app/
│   ├── config.py                # APP_VERSION y configuración pydantic-settings
│   ├── database.py              # Engine SQLAlchemy, SessionLocal, Base y get_db()
│   ├── domain.py                # Reglas puras (DSR, secuencia, capas, Doble XP)
│   ├── models.py                # ORM: Subject, Topic, StudySession, SessionAppliedTopic
│   ├── schemas.py               # Contratos Pydantic v2 (entrada, salida y analítica)
│   ├── seed.py                  # Cargador inicial idempotente vía app/domain.py
│   ├── main.py                  # FastAPI, lifespan, /api/health, routers y estáticos
│   ├── routers/
│   │   ├── subjects.py          # /api/subjects
│   │   ├── topics.py            # /api/topics (+ recall-status y merge)
│   │   ├── sessions.py          # /api/sessions (+ preview y export/csv)
│   │   └── analytics.py         # /api/analytics/summary
│   └── static/
│       ├── index.html           # Interfaz modular del Espejo Analítico Visual
│       ├── css/styles.css       # Tema Tokyo Night, heatmap y componentes
│       └── js/
│           ├── api.js           # Cliente HTTP centralizado
│           ├── timer.js         # Motor dual Pomodoro -> Flow y Cronómetro Libre
│           ├── charts.js        # Las 5 visualizaciones Munzner con Chart.js
│           └── app.js           # Orquestador de vistas, modales y flujos CRUD
└── tests/
    ├── test_domain.py           # 40 pruebas unitarias del dominio puro
    └── test_api.py              # 7 pruebas de integración aisladas en PostgreSQL
```

## Convenciones del repositorio

- **Commits:** Conventional Commits en español (`feat`, `fix`, `build`, `chore`, `docs`, `test`, `refactor`, `style`).
- **Versionado:** Semantic Versioning por hitos ejecutables (`v0.1.0` → `v0.2.0` → `v0.3.0` → `v0.4.0` → `v1.0.0` → `v2.0.0`).
