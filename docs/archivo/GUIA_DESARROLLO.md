# Guía de Arquitectura y Desarrollo Paso a Paso — Fase I (Núcleo v1.0.0)

> **Documento histórico (archivado):** Manual original de construcción de la Fase I (`v1.0.0`, antes del rebranding a **Heurix**). El proyecto actual se encuentra en **Heurix `v1.2.0`** con Modo Trabajo, Etiquetas, Alembic, servicios backend, frontend modular 100 % offline y Deuda Cognitiva; consulta [`README.md`](../../README.md) y [`docs/TUTORIAL_APP_WEB.md`](../TUTORIAL_APP_WEB.md).
>
> **Propósito original:** Manual técnico autocontenido y paso a paso para construir el núcleo `v1.0.0` (Núcleo Analítico, Motor Dual de Tiempo y Espejo Analítico Visual) alineado con [`docs/CONTEXTO_FUENTES.md`](../CONTEXTO_FUENTES.md).
>
> **Relación con la Fase II (`v2.0.0`):** El borrador de gamificación visual y laboratorio se encuentra en [`docs/GUIA_DESARROLLO_V2.md`](../GUIA_DESARROLLO_V2.md).

---

## Tabla de Contenidos

1. [Visión General y Principios Pedagógicos Aplicados al Software](#1-visión-general-y-principios-pedagógicos-aplicados-al-software)
2. [Principios de Ingeniería y Anti-Patrones a Evitar](#2-principios-de-ingeniería-y-anti-patrones-a-evitar)
3. [Stack Tecnológico y Justificación](#3-stack-tecnológico-y-justificación)
4. [Arquitectura del Sistema y Estructura del Repositorio](#4-arquitectura-del-sistema-y-estructura-del-repositorio)
5. [Especificación del Modelo de Datos Relacional (PostgreSQL 16)](#5-especificación-del-modelo-de-datos-relacional-postgresql-16)
6. [Especificación del Dominio Puro y Reglas Matemáticas (`app/domain.py`)](#6-especificación-del-dominio-puro-y-reglas-matemáticas-appdomainpy)
7. [Contrato Completo de la API REST](#7-contrato-completo-de-la-api-rest)
8. [Convenciones de Versionado (Git, Conventional Commits y SemVer)](#8-convenciones-de-versionado-git-conventional-commits-y-semver)
9. [Plan de Implementación Paso a Paso (Fases 0 a 8 → `v1.0.0`)](#9-plan-de-implementación-paso-a-paso-fases-0-a-8--v100)
   - [Fase 0: Preparación del Entorno y Repositorio (Completada)](#fase-0-preparación-del-entorno-y-repositorio-completada)
   - [Fase 1: Infraestructura Contenerizada con Docker y PostgreSQL (Completada — `v0.1.0`)](#fase-1-infraestructura-contenerizada-con-docker-y-postgresql-completada--v010)
   - [Fase 2: Capa de Dominio Pura y Pruebas Unitarias](#fase-2-capa-de-dominio-pura-y-pruebas-unitarias)
   - [Fase 3: Persistencia Relacional de 3 Niveles con SQLAlchemy y PostgreSQL](#fase-3-persistencia-relacional-de-3-niveles-con-sqlalchemy-y-postgresql)
   - [Fase 4: Contratos Pydantic y API REST (Materias, Temas y Sesiones)](#fase-4-contratos-pydantic-y-api-rest-materias-temas-y-sesiones)
   - [Fase 5: Motor Analítico y Agregaciones del Espejo Visual](#fase-5-motor-analítico-y-agregaciones-del-espejo-visual)
   - [Fase 6: Interfaz Web Modular, Motor Dual de Tiempo y 5 Gráficas Munzner](#fase-6-interfaz-web-modular-motor-dual-de-tiempo-y-5-gráficas-munzner)
   - [Fase 7: Carga de Datos Iniciales (Seed), Exportación y Persistencia Docker](#fase-7-carga-de-datos-iniciales-seed-exportación-y-persistencia-docker)
   - [Fase 8: Verificación Integral, Documentación y Liberación `v1.0.0`](#fase-8-verificación-integral-documentación-y-liberación-v100)
10. [Glosario de Conceptos Fundamentales](#10-glosario-de-conceptos-fundamentales)

---

## 1. Visión General y Principios Pedagógicos Aplicados al Software

### El problema
La mayoría de los rastreadores de estudio miden únicamente **horas acumuladas** y **sensación inmediata de fluidez**, asumiendo que estudiar más tiempo o sentir poca fricción equivale a aprender. La evidencia cognitiva demuestra lo contrario (véase [`docs/CONTEXTO_FUENTES.md`](CONTEXTO_FUENTES.md)):

1. **Ilusión de fluidez:** El rendimiento inmediato (*performance*) suele invertir el orden del aprendizaje duradero (*learning*), que solo se comprueba tras un intervalo diferido ($\Delta t \ge 1\text{ día}$).
2. **Sesgo al estimar porcentajes de IA:** Pedir al usuario que adivine "qué porcentaje de IA usó" es impreciso y sesgado por la propia delegación cognitiva. Es más riguroso registrar un **hecho conductual discreto (`Nivel 0`–`3`)** y dejar que la aplicación calcule porcentajes reales por materia y semana.
3. **Captura con demasiada fricción:** Formularios largos o exámenes obligatorios provocan abandono y sesgo de supervivencia (dejar de registrar sesiones malas o entregas de emergencia).
4. **Entornos no reproducibles y almacenamiento frágil:** Guardar sesiones en archivos CSV sobrescritos o mezclar lógica, vista y datos impide integridad referencial y análisis longitudinal.

### La solución: StudyTracker v1.0.0
**StudyTracker** es una aplicación web contenerizada en Docker + PostgreSQL construida alrededor de **cinco decisiones pedagógicas traducidas a software**:

1. **Espejo Analítico Visual (Sin Coaching Invasivo):** El dashboard no regaña ni dicta qué estudiar; utiliza franjas y líneas de referencia (marco *What–Why–How* de Munzner) para que el estudiante vea patrones al instante y decida con autonomía.
2. **Jerarquía Flexible de 3 Niveles + Evolución de Temas:** `Contexto` → `Materia / Proyecto` → `Tema / Hito`, con soporte para **Fusionar** etiquetas duplicadas, **Encadenar** (`Viene de...`) y registrar **Transferencia Aplicada** entre materias.
3. **Motor Dual de Tiempo (`Pomodoro` → `Flow` y `Cronómetro Libre`):** Permite arrancar en Pomodoro cuando hay fricción, continuar en `Flow` sin cortar la memoria de trabajo al terminar el bloque, o usar Cronómetro Libre, con registro discreto de `[Interrupción]`.
4. **Captura Conductual Ultra-Rápida ($< 15\text{ s}$) y Micro-Chequeo Condicional:**
   - *Pre-sesión:* ubicación, `energy_level` (`1`–`5`) y micro-chequeo de recuerdo de 30 s **solo** cuando el tema ya se estudió en un día anterior ($\Delta t \ge 1\text{ d}$) dentro de `Escuela` o `Certificación`.
   - *Post-sesión:* 1–2 chips de actividad, soporte físico (`Papel + pantalla` vs. `Solo pantalla`), nivel discreto de IA (`0`–`3`), esfuerzo percibido (1 toque) y transferencia aplicada opcional.
5. **Honestidad Protegida y Doble Progresión (Preparado para v2.0):** Sin rachas diarias punitivas ni castigos por reportar olvido o delegación `Nivel 3`. La `XP de Avatar` premia el hábito honesto; la `XP de Maestría` refleja únicamente aprendizaje activo con factor anti-*cramming*.

---

## 2. Principios de Ingeniería y Anti-Patrones a Evitar

1. **Separación estricta de responsabilidades (SoC):** El navegador captura hechos y renderiza gráficos; FastAPI valida y coordina; `app/domain.py` calcula con funciones puras; SQLAlchemy/PostgreSQL persiste con integridad ACID.
2. **Dominio puro y aislado:** `app/domain.py` solo importa la librería estándar de Python (`enum`, `dataclasses`, `datetime`, `math`). No conoce HTTP ni SQLAlchemy.
3. **Log de eventos crudos + estado derivable:** Cada sesión se guarda como un evento atómico estructurado (incluyendo `experimental_modules` en JSONB para extensibilidad futura), mientras `topics` mantiene su estado evolutivo de memoria DSR.
4. **Integridad en dos capas (Schema-First + Constraints SQL):** Pydantic rechaza datos inválidos antes de tocar la BD (`422`), y PostgreSQL respalda las reglas críticas con `CHECK`, `UNIQUE` y `FOREIGN KEY`.
5. **Crecimiento incremental y verificable:** Cada paso termina con una prueba concreta (unitaria, SQL, Swagger o navegador) y un **commit atómico** en español.

### Anti-patrones que evitaremos deliberadamente

| Anti-patrón | Por qué daña el proyecto | Cómo lo evitamos en StudyTracker |
| :--- | :--- | :--- |
| **Texto libre para temas (`subtopic` plano)** | Impide calcular $\Delta t$, estabilidad $S$, ventana óptima, fusiones o transferencias. | Tabla relacional `topics` vinculada a `subjects` y `study_sessions`. |
| **Porcentajes de IA adivinados a mano** | Genera datos ruidosos y tramposos; rompe el rigor analítico. | Escala conductual discreta `ai_delegation_level` (`0`–`3`); porcentajes derivados por SQL/backend. |
| **Pedir secuencia Bloqueado/Intercalado al usuario** | Añade clics redundantes y errores de clasificación. | Detección automática en `domain.py` analizando los temas/materias del mismo día. |
| **Castigar sesiones de Nivel 3 u olvido en la XP base** | Incentiva a ocultar sesiones reales (*sesgo de supervivencia*). | Doble XP con **Candado Anti-Trampa**: `avatar_xp` es 100% neutro a IA y esfuerzo; `mastery_xp` refleja calidad real. |
| **Lógica matemática duplicada en JS** | Las fórmulas en frontend y backend divergen inevitablemente. | `POST /api/sessions/preview` calcula en el servidor usando `app/domain.py`. |
| **Archivos JS monolíticos** | Un solo archivo de 2,000 líneas es imposible de depurar. | Módulos ES separados: `api.js`, `timer.js`, `charts.js`, `app.js`. |

---

## 3. Stack Tecnológico y Justificación

| Capa | Tecnología | Versión | Por qué se elige |
| :--- | :--- | :--- | :--- |
| **Contenedores** | **Docker** + **Docker Compose** | Compose v2+ | Garantiza ejecución reproducible en cualquier máquina con red privada y volúmenes persistentes. |
| **Base de Datos** | **PostgreSQL** | `16-alpine` | Integridad referencial estricta (`FK`, `CHECK`, transacciones ACID) + soporte nativo de `JSONB` para chips de actividades, alias fusionados y `experimental_modules`. |
| **Backend** | **Python** + **FastAPI** + **Uvicorn** | `3.12` / `0.115` / `0.34` | Tipado estático moderno, validación automática y documentación interactiva OpenAPI en `/docs`. |
| **ORM y Driver** | **SQLAlchemy 2.0** + **psycopg v3** | `2.0.36` / `3.2.3` | Mapeo tipado moderno (`Mapped`, `mapped_column`), prevención de inyección SQL y soporte nativo de `JSONB` en PostgreSQL. |
| **Validación / Config** | **Pydantic v2** + **pydantic-settings** | `2.10.4` / `2.7.0` | Contratos estrictos de entrada/salida y lectura validada de `.env`. |
| **Frontend** | **HTML5 + Tailwind CSS + JS ES Modules + Chart.js** | CDN / Nativo | Cero complejidad de bundlers (Webpack/Vite) manteniendo modularidad real y las 5 visualizaciones de Munzner. |
| **Pruebas** | **pytest** + **httpx** | `8.3.4` / `0.28.1` | Pruebas unitarias en milisegundos para dominio y pruebas de integración HTTP sobre FastAPI. |

---

## 4. Arquitectura del Sistema y Estructura del Repositorio

### Diagrama de Contenedores y Capas

```mermaid
flowchart LR
    USER["Usuario (Navegador Web)"]

    subgraph DOCKER["Entorno Docker Compose (Red Interna Privada)"]
        subgraph APP_CONTAINER["Contenedor: app (Python 3.12 + FastAPI)"]
            STATIC["Frontend Modular<br/>(HTML / Tailwind / JS / Chart.js)"]
            ROUTERS["Capa API REST<br/>(subjects, topics, sessions, analytics)"]
            SCHEMAS["Validación<br/>(Pydantic schemas)"]
            DOMAIN["Dominio Puro<br/>(DSR, Secuencia, Capas, Doble XP)"]
            ORM["Capa Persistencia<br/>(SQLAlchemy ORM)"]
        end

        subgraph DB_CONTAINER["Contenedor: db (PostgreSQL 16)"]
            PG[("Base de Datos<br/>studytracker_db<br/>(4 tablas + JSONB)")]
        end

        VOL[("Volumen Docker<br/>studytracker_pgdata")]
    end

    USER <-->|"HTTP :8000<br/>(UI y JSON)"| STATIC
    STATIC <-->|"fetch /api/*"| ROUTERS
    ROUTERS --> SCHEMAS
    ROUTERS --> DOMAIN
    ROUTERS --> ORM
    ORM <-->|"TCP :5432<br/>(SQL via psycopg)"| PG
    PG <-->|"Persistencia en disco"| VOL
```

### Flujo de una petición (ejemplo: registrar una sesión completada)

```mermaid
sequenceDiagram
    participant UI as Navegador (app.js / timer.js)
    participant API as FastAPI (routers/sessions.py)
    participant VAL as Pydantic (schemas.py)
    participant DOM as Dominio (domain.py)
    participant DB as PostgreSQL (db)

    UI->>API: GET /api/topics/{id}/recall-status (al iniciar)
    API->>DB: Consulta último repaso y estabilidad S del tema
    API->>DOM: Calcula delta_t, accesibilidad R y ventana óptima
    API-->>UI: { show_recall_check: true/false, in_optimal_window, delta_t }

    UI->>API: POST /api/sessions (JSON al finalizar)
    API->>VAL: Valida rangos, chips (1-2), nivel IA (0-3), horarios
    API->>DB: Consulta sesiones previas del día y estado del tema
    API->>DOM: Calcula duración, franja, secuencia diaria, capa, Doble XP y nuevo estado DSR
    DOM-->>API: Valores derivados deterministas
    API->>DB: Transacción ACID: INSERT study_sessions + INSERT session_applied_topics + UPDATE topics
    DB-->>API: Registros guardados
    API-->>UI: HTTP 201 Created (sesión enriquecida + estado actualizado del tema)
```

### Estructura Objetivo del Repositorio (`v1.0.0`)

```text
studytracker-app/
├── .env.example                 # Plantilla pública de variables de entorno
├── .env                         # Variables reales locales (excluido en .gitignore)
├── .gitignore                   # Exclusiones de Git (incluye .env y context/)
├── .dockerignore                # Exclusiones de imagen Docker (incluye docs/ y context/)
├── Dockerfile                   # Imagen Python 3.12-slim optimizada por capas
├── docker-compose.yml           # Orquestación app + db + volumen + healthchecks
├── requirements.txt             # Dependencias Python con versiones fijadas
├── README.md                    # Documentación principal y guía de inicio rápido
├── context/                     # Notas locales privadas (ignorado por Git y Docker)
├── docs/
│   ├── CONTEXTO_FUENTES.md      # Síntesis científica y banco maestro de referencias
│   ├── GUIA_DESARROLLO.md       # Esta guía paso a paso (Fase I: v1.0.0)
│   └── GUIA_DESARROLLO_V2.md    # Guía paso a paso de expansión (Fase II: v2.0.0)
├── data/
│   └── seed_example.json        # Datos realistas de muestra para carga inicial (v1.0.0)
├── app/
│   ├── __init__.py
│   ├── config.py                # APP_VERSION y configuración pydantic-settings
│   ├── database.py              # Engine SQLAlchemy, SessionLocal, Base y get_db()
│   ├── domain.py                # Reglas de negocio puras (DSR, secuencia, capas, Doble XP)
│   ├── models.py                # ORM: Subject, Topic, StudySession, SessionAppliedTopic
│   ├── schemas.py               # Contratos Pydantic de entrada, salida y analítica
│   ├── seed.py                  # Carga inicial idempotente de materias, temas y sesiones
│   ├── main.py                  # FastAPI, lifespan, /api/health, routers y archivos estáticos
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── subjects.py          # CRUD de materias/proyectos (/api/subjects)
│   │   ├── topics.py            # CRUD de temas, recall-status y merge (/api/topics)
│   │   ├── sessions.py          # CRUD de sesiones, preview y export CSV (/api/sessions)
│   │   └── analytics.py         # Resumen unificado para las 5 gráficas (/api/analytics)
│   └── static/
│       ├── index.html           # Interfaz semántica responsiva (Tailwind + Chart.js)
│       ├── css/
│       │   └── styles.css       # Estilos complementarios (heatmap, pills, transiciones)
│       └── js/
│           ├── api.js           # Cliente HTTP centralizado para /api/*
│           ├── timer.js         # Motor dual: Pomodoro -> Flow, Cronómetro e Interrupciones
│           ├── charts.js        # Las 5 visualizaciones del Espejo Analítico Visual
│           └── app.js           # Controlador de vistas, formularios, modales y filtros
└── tests/
    ├── __init__.py
    ├── test_domain.py           # Pruebas unitarias de todas las reglas puras
    └── test_api.py              # Pruebas de integración de endpoints y transacciones
```

---

## 5. Especificación del Modelo de Datos Relacional (PostgreSQL 16)

El modelo utiliza **4 tablas normalizadas** que implementan la jerarquía de 3 niveles (`Contexto` → `Materia/Proyecto` → `Tema/Hito`), el log de eventos atómicos y la relación de transferencia aplicada entre temas.

### Diagrama Entidad-Relación

```mermaid
erDiagram
    SUBJECTS ||--o{ TOPICS : "agrupa"
    TOPICS ||--o{ TOPICS : "viene_de (parent_topic_id)"
    SUBJECTS ||--o{ STUDY_SESSIONS : "contiene"
    TOPICS ||--o{ STUDY_SESSIONS : "registra"
    STUDY_SESSIONS ||--o{ SESSION_APPLIED_TOPICS : "aplica"
    TOPICS ||--o{ SESSION_APPLIED_TOPICS : "transferido_en"

    SUBJECTS {
        int id PK
        varchar name UK "Nombre único de materia o proyecto"
        varchar context "Escuela | Certificación | Proyecto Personal | Interés Libre"
        varchar color "Hexadecimal (#6366f1)"
        numeric weekly_goal_hours "Meta semanal en horas (> 0)"
        timestamptz created_at
    }

    TOPICS {
        int id PK
        int subject_id FK "subjects.id (ON DELETE CASCADE)"
        varchar name "Nombre del tema o hito (UNIQUE por subject_id)"
        int parent_topic_id FK "topics.id nullable (ON DELETE SET NULL)"
        jsonb merged_aliases "Lista JSON de nombres fusionados"
        date target_exam_date "Fecha objetivo opcional para ventana de repaso"
        timestamptz last_reviewed_at "Último repaso o sesión del tema"
        numeric estimated_stability_days "Estabilidad DSR S en días (> 0)"
        numeric empirical_difficulty "Dificultad empírica D (0.0 a 1.0)"
        int review_count "Número de revisitas/sesiones (>= 0)"
        int mastery_xp "XP de Maestría acumulada en el tema (>= 0)"
        varchar mastery_tier "Sin_Iniciar | Bronce | Plata | Oro | Cristal"
        timestamptz created_at
    }

    STUDY_SESSIONS {
        int id PK
        int subject_id FK "subjects.id (ON DELETE CASCADE)"
        int topic_id FK "topics.id nullable (ON DELETE SET NULL)"
        date session_date "Fecha de la sesión (YYYY-MM-DD)"
        time start_time "Hora inicio (HH:MM)"
        time end_time "Hora fin (HH:MM)"
        int duration_minutes "Calculado: duración neta (> 0)"
        varchar time_slot "Calculado: Madrugada | Mañana | Tarde | Noche"
        varchar timer_mode "pomodoro | pomodoro_to_flow | free_stopwatch"
        int breaks_taken "Descansos tomados (>= 0)"
        int interruptions_count "Interrupciones marcadas (>= 0)"
        int energy_level "Pre-sesión: energía inicial (1 a 5)"
        varchar delayed_recall_check "Pre-sesión: good | effortful_ok | forgot | NULL"
        numeric days_since_last_touch "Calculado: delta_t en días (nullable)"
        boolean was_in_optimal_window "Calculado: si cayó en ventana óptima"
        jsonb activities "Post-sesión: 1 a 2 chips de actividad"
        varchar medium "Post-sesión: paper_and_screen | screen_only"
        int ai_delegation_level "Post-sesión: escala discreta (0 a 3)"
        varchar perceived_effort "Post-sesión: fluida | retadora | pesada | me_atore"
        varchar daily_sequence_type "Calculado: blocked | interleaved_related | interleaved_cross_subject"
        int same_topic_daily_block_index "Calculado: índice k diario (>= 1)"
        varchar progress_layer "Calculado: consolidado_generativo | construccion_andamiaje | pasivo_delegado"
        int avatar_xp_earned "Calculado: XP de Avatar (>= 0)"
        int mastery_xp_earned "Calculado: XP de Maestría (>= 0)"
        text notes "Bitácora breve opcional"
        jsonb experimental_modules "Extensibilidad Laboratorio v2.0"
        timestamptz created_at
    }

    SESSION_APPLIED_TOPICS {
        int session_id PK,FK "study_sessions.id (ON DELETE CASCADE)"
        int topic_id PK,FK "topics.id (ON DELETE CASCADE)"
    }
```

### Decisiones de integridad en PostgreSQL (Por qué importa cada una)
- **`UNIQUE (subject_id, name)` en `topics`:** Permite que dos materias distintas tengan un tema con nombre genérico (ej. *"Introducción"*), pero impide duplicados dentro de la misma materia.
- **`ON DELETE SET NULL` en `topics.parent_topic_id` y `study_sessions.topic_id`:** Si se elimina un tema padre o un subtema, no destruye el historial completo de sesiones ni rompe el árbol.
- **Tabla puente `session_applied_topics` (en lugar de array JSON de IDs):** Garantiza integridad referencial real al enlazar transferencias entre materias y permite consultas SQL rápidas para el cálculo de retención y el futuro grafo de transferencias.
- **Columnas `JSONB` estratégicas (`activities`, `merged_aliases`, `experimental_modules`):** PostgreSQL almacena `JSONB` en formato binario indexable. Evita crear micro-tablas innecesarias para los 1–2 chips de actividad y prepara la puerta limpia para los Módulos Experimentales de `v2.0.0` sin alterar el esquema.
- **Restricciones `CHECK` en BD:**
  - `subjects.weekly_goal_hours > 0`
  - `topics.estimated_stability_days > 0`, `topics.empirical_difficulty BETWEEN 0 AND 1`, `topics.review_count >= 0`, `topics.mastery_xp >= 0`
  - `study_sessions.duration_minutes > 0`, `breaks_taken >= 0`, `interruptions_count >= 0`, `energy_level BETWEEN 1 AND 5`, `ai_delegation_level BETWEEN 0 AND 3`, `same_topic_daily_block_index >= 1`, `avatar_xp_earned >= 0`, `mastery_xp_earned >= 0`
- **Índices explícitos:** `topics(subject_id)`, `study_sessions(subject_id)`, `study_sessions(topic_id)` y `study_sessions(session_date)`.

---

## 6. Especificación del Dominio Puro y Reglas Matemáticas (`app/domain.py`)

Todas las reglas siguientes son **funciones puras** (mismas entradas → mismas salidas, sin BD, sin reloj global oculto, sin efectos secundarios).

### 6.1 Catálogos controlados (`str, Enum`)

- **`SubjectContext`:**
  - `Escuela`
  - `Certificación`
  - `Proyecto Personal`
  - `Interés Libre`
- **`TimerMode`:**
  - `pomodoro`
  - `pomodoro_to_flow`
  - `free_stopwatch`
- **`DelayedRecallCheck`:**
  - `good` (*Lo recordé bien*)
  - `effortful_ok` (*Me costó pero salió*)
  - `forgot` (*Se me había olvidado*)
- **`ActivityType`** (se capturan **1 o 2 chips** sin duplicados por sesión):
  - `recuperacion_activa` (ejercicios sin apuntes, *brain dump*, flashcards, auto-examen)
  - `generativa_elaborativa` (Feynman, explicar con palabras propias, preguntas en Obsidian, mapas propios)
  - `ejemplos_resueltos` (seguir soluciones paso a paso o pistas mínimas al iniciar tema complejo)
  - `ejecucion_construccion` (programar, diseñar, redactar entregables)
  - `pasiva` (releer apuntes/libros, ver clases/videos, subrayar)
- **`StudyMedium`:**
  - `paper_and_screen` (*Papel + pantalla*)
  - `screen_only` (*Solo pantalla*)
- **`AiDelegationLevel`** (`int`: `0`, `1`, `2`, `3`):
  - `0`: Sin IA (trabajo autónomo completo)
  - `1`: Pistas / Verificación (*Brain-First*: intento propio previo)
  - `2`: Explicación / Andamiaje Guiado
  - `3`: Respuesta Directa / Delegación Total (*Dependent Offloading*)
- **`PerceivedEffort`:**
  - `fluida` (*Fluida*)
  - `retadora` (*Retadora*)
  - `pesada` (*Pesada*)
  - `me_atore` (*Me atoré*)
- **`DailySequenceType`** (calculado automáticamente):
  - `blocked` (un solo tema o materia en el día)
  - `interleaved_related` ($\ge 2$ temas distintos dentro de la misma materia en el día)
  - `interleaved_cross_subject` ($\ge 2$ materias distintas en el día sin mezclar temas internos)
- **`ProgressLayer`** (calculado automáticamente):
  - `consolidado_generativo`
  - `construccion_andamiaje`
  - `pasivo_delegado`
- **`MasteryTier`** (insignia viva del tema):
  - `Sin_Iniciar`, `Bronce`, `Plata`, `Oro`, `Cristal`

### 6.2 Duración Neta y Franja Horaria Circadiana
- **`calculate_duration_minutes(start_time, end_time) -> int`:**
  - Calcula diferencia en minutos. Si `end_time < start_time`, asume cruce de medianoche (`+ 1440` min).
  - Si `end_time == start_time`, lanza `ValueError("La duración de la sesión debe ser mayor a 0 minutos.")`.
- **`determine_time_slot(start_time) -> str`:**
  - `00:00`–`05:59` → `Madrugada`
  - `06:00`–`11:59` → `Mañana`
  - `12:00`–`17:59` → `Tarde`
  - `18:00`–`23:59` → `Noche`

### 6.3 Modelo DSR Simplificado: Accesibilidad ($R$), Ventana Óptima y Estado del Tema
- **Accesibilidad estimada (`calculate_retrievability(days_since_last_touch, stability_days) -> float`):**
  $$R(\Delta t, S) = e^{-\Delta t / S} \in (0, 1]$$
  Si `days_since_last_touch <= 0`, devuelve `1.0`.
- **Condición del micro-chequeo de 30 s (`should_prompt_recall_check(context, days_since_last_touch) -> bool`):**
  - Devuelve `True` **únicamente** si `context in {Escuela, Certificación}` y `days_since_last_touch is not None` y `days_since_last_touch >= 1.0`.
  - Nunca aparece en temas nuevos ni en `Proyecto Personal` o `Interés Libre`.
- **Ventana Óptima de Repaso (`is_in_optimal_window(days_since_last_touch, stability_days, target_exam_date=None, reference_date=None) -> bool`):**
  - Si `days_since_last_touch is None` o `< 1.0`: `False` (exige al menos un ciclo de sueño de 24 h).
  - Calcula $R = e^{-\Delta t / S}$.
  - Caso general: está en la franja dulce si **$0.65 \le R \le 0.90$** (suficiente olvido para generar esfuerzo productivo $\Delta S$, pero sin haber perdido el esquema).
  - Si el tema tiene `target_exam_date` futura ($RI > 0$ días restantes): también se considera en ventana óptima si $\Delta t$ cae en la cresta de Cepeda ($0.10 \cdot RI \le \Delta t \le 0.25 \cdot RI$ con mínimo de `1.0` día).
- **Actualización de Estabilidad ($S$) y Dificultad ($D$) (`update_topic_memory_state`):**
  - **Primera sesión del tema (`review_count == 0`):**
    - Si `progress_layer == "pasivo_delegado"`: $S_{\text{nuevo}} = 1.0$, $D_{\text{nuevo}} = 0.50$.
    - En caso contrario: $S_{\text{nuevo}} = 2.0$, $D_{\text{nuevo}} = 0.50$.
  - **Revisita con micro-chequeo (`delayed_recall_check` no nulo y $\Delta t \ge 1.0$):**
    - `effortful_ok` (*Me costó pero salió* — mayor salto $\Delta S$):
      $$S_{\text{nuevo}} = \text{round}\big(S \times (1.80 + 0.50 \cdot (1 - R)),\ 2\big), \quad D_{\text{nuevo}} = \text{clamp}(D + 0.02,\ 0.10,\ 0.95)$$
    - `good` (*Lo recordé bien*):
      $$S_{\text{nuevo}} = \text{round}\big(S \times (1.50 + 0.30 \cdot (1 - R)),\ 2\big), \quad D_{\text{nuevo}} = \text{clamp}(D - 0.05,\ 0.10,\ 0.95)$$
    - `forgot` (*Se me había olvidado*):
      $$S_{\text{nuevo}} = \max\!\big(1.0,\ \text{round}(S \times 0.45,\ 2)\big), \quad D_{\text{nuevo}} = \text{clamp}(D + 0.10,\ 0.10,\ 0.95)$$
  - **Sesión adicional el mismo día ($\Delta t < 1.0$) o sin micro-chequeo:**
    - Mantiene $S$ y $D$ actuales (protege contra inflar estabilidad mediante *cramming* el mismo día).
  - **Actualización por Transferencia Aplicada (`apply_transfer_boost(stability_days, difficulty)`):**
    - Cuando otro tema o proyecto enlaza este tema como aplicado: $S_{\text{nuevo}} = \text{round}(S \times 2.0,\ 2)$ y $D_{\text{nuevo}} = \text{clamp}(D - 0.05,\ 0.10,\ 0.95)$.
- **Insignia viva del tema (`determine_mastery_tier(stability_days, review_count, mastery_xp) -> MasteryTier`):**
  - `review_count == 0 and mastery_xp == 0` → `Sin_Iniciar`
  - $S < 7.0$ → `Bronce`
  - $7.0 \le S < 21.0$ → `Plata`
  - $21.0 \le S < 60.0$ → `Oro`
  - $S \ge 60.0$ → `Cristal`

### 6.4 Detección Automática de Secuencia Diaria y Capas de Progreso
- **`classify_daily_sequence(day_entries: list[tuple[int, int | None]], current_subject_id: int, current_topic_id: int | None) -> DailySequenceType`:**
  - `day_entries` contiene los pares `(subject_id, topic_id)` de las sesiones ya registradas ese mismo día (incluyendo la actual).
  - Si dentro de `current_subject_id` hay **$\ge 2$ `topic_id` no nulos distintos** ese día → **`interleaved_related`**.
  - Si no, y existen **$\ge 2$ `subject_id` distintos** ese día → **`interleaved_cross_subject`**.
  - En cualquier otro caso → **`blocked`**.
- **`classify_progress_layer(activities: list[ActivityType], ai_delegation_level: int) -> ProgressLayer`:**
  1. Si `ai_delegation_level == 3` o `set(activities) == {ActivityType.PASIVA}` → **`pasivo_delegado`**.
  2. Si `ai_delegation_level in (0, 1)` y `any(a in {ActivityType.RECUPERACION_ACTIVA, ActivityType.GENERATIVA_ELABORATIVA} for a in activities)` → **`consolidado_generativo`**.
  3. En cualquier otro caso (`ejecucion_construccion`, `ejemplos_resueltos` o uso de IA `Nivel 2`) → **`construccion_andamiaje`**.

### 6.5 Motor Matemático de Doble XP (Candado Anti-Trampa + Anti-Cramming)

Para dejar la matemática de progresión 100% estable desde `v1.0.0` (y reutilizable directamente por la capa de Avatar y Cofres en `v2.0.0`):

- **Bloques de tiempo:** $\text{bloques} = \text{duration\_minutes} / 25.0$.
- **Tope diario de fatiga para Avatar XP:** máximo `10` bloques (`250` minutos efectivos/día) aportan XP base de Avatar (evita *cramming* extremo sin castigar al usuario).

#### A. XP de Avatar (Hábito y Honestidad — Permanente)
**Regla del Candado Anti-Trampa:** No depende **jamás** de `ai_delegation_level` ni de `perceived_effort`.

$$\text{XP}_{\text{Avatar}} = \text{round}(25 \cdot \text{bloques}_{\text{efectivos}}) + B_{\text{flow}} + B_{\text{chequeo}} + B_{\text{ventana}} + B_{\text{entrelazado}} + B_{\text{transfer}}$$

- $B_{\text{flow}}$: `+15` si `timer_mode == "pomodoro_to_flow"` y `duration_minutes >= 40`; si no, `0`.
- $B_{\text{chequeo}}$: `+10` si `delayed_recall_check is not None` (incluso si marcó `forgot`); si no, `0`.
- $B_{\text{ventana}}$: `+20` si `was_in_optimal_window` es `True`; si no, `0`.
- $B_{\text{entrelazado}}$: `+15` si `daily_sequence_type == "interleaved_related"` y aún no se otorgó ese bono hoy; si no, `0`.
- $B_{\text{transfer}}$: `+25` por cada tema distinto enlazado en Transferencia Aplicada.

#### B. XP de Maestría (Aprendizaje Real — Con Anti-Cramming)

$$\text{XP}_{\text{Maestría}} = \text{round}\Big((25 \cdot \text{bloques}) \times M_{\text{actividad}} \times M_{\text{soporte}} \times M_{\text{IA}} \times M_{\text{flow}} \times M_{\text{espaciado}} \times D_{\text{cram}}(k)\Big) + B^{\text{M}}_{\text{chequeo}} + B^{\text{M}}_{\text{entrelazado}}$$

- **$M_{\text{actividad}}$:** `1.25` si contiene `recuperacion_activa` o `generativa_elaborativa`; `1.00` si contiene `ejecucion_construccion` o `ejemplos_resueltos`; `0.20` si es únicamente `pasiva`.
- **$M_{\text{soporte}}$:** `1.10` si `medium == "paper_and_screen"`; `1.00` si `screen_only`.
- **$M_{\text{IA}}$:** `1.00` (`Nivel 0` o `1`), `0.60` (`Nivel 2`), `0.00` (`Nivel 3`).
- **$M_{\text{flow}}$:** `1.20` si `timer_mode == "pomodoro_to_flow"` y `duration_minutes >= 40`; si no, `1.00`.
- **$M_{\text{espaciado}}$:** `1.50` si `was_in_optimal_window` es `True`; si no, `1.00`.
- **Factor Anti-Cramming $D_{\text{cram}}(k)$** (donde $k \ge 1$ es el número de sesión del mismo tema en el mismo día):
  $$D_{\text{cram}}(k) = \begin{cases} 1.00 & \text{si } k \in \{1, 2\} \\ 0.70 & \text{si } k = 3 \\ 0.30 & \text{si } k \ge 4 \end{cases}$$
- **$B^{\text{M}}_{\text{chequeo}}$:** `effortful_ok` → `+30`, `good` → `+20`, `forgot` → `+10` (re-codificación), `None` → `0`.
- **$B^{\text{M}}_{\text{entrelazado}}$:** `+20` si `daily_sequence_type == "interleaved_related"`; si no, `0`.
- **Bono al tema original por Transferencia Aplicada:** cada tema enlazado en `session_applied_topics` recibe **`+40` XP de Maestría** directamente en `topics.mastery_xp`.

#### C. Curva de Nivel Polinomial Suave (Zona de Flow)
Para pasar del nivel $L$ al nivel $L + 1$:

$$\text{XP}_{\text{req}}(L) = \text{round}\!\left(100 \times L^{1.45}\right)$$

- Nivel 1 inicia en `0 XP`; pasar de Nivel 1 → 2 requiere `100 XP`; Nivel 2 → 3 requiere `273 XP` (`373 XP` acumulados); Nivel 3 → 4 requiere `492 XP` (`865 XP` acumulados).
- `calculate_level_progress(total_xp: int)` devuelve `{ level, current_level_xp, xp_for_next_level, xp_into_level, progress_pct }`.
- **Consistencia semanal flexible (sin rachas punitivas):** Se contabilizan los **días distintos activos en la semana ISO actual** frente a una meta flexible (por defecto `4` días/semana). Nunca hay penalización ni reinicio punitivo por descansar un día.

---

## 7. Contrato Completo de la API REST

Todos los endpoints viven bajo `/api`, usan JSON UTF-8 y códigos HTTP estándar (`200`, `201`, `204`, `400`, `404`, `409`, `422`, `503`).

### Salud del Sistema
| Método | Ruta | Propósito | Respuesta |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Verifica API, versión activa (`APP_VERSION`) y conexión real a PostgreSQL (`SELECT 1`). | `200 OK` o `503 Service Unavailable` |

### Materias / Proyectos (`/api/subjects`)
| Método | Ruta | Propósito | Respuesta |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/subjects` | Lista materias con conteo de temas, sesiones, horas totales, horas consolidadas y Tasa Brain-First. | `200 OK` |
| `POST` | `/api/subjects` | Crea una materia o proyecto validando `context` y unicidad del nombre. | `201 Created` o `409 Conflict` |
| `GET` | `/api/subjects/{id}` | Obtiene una materia por ID con sus temas activos. | `200 OK` o `404 Not Found` |
| `PUT` | `/api/subjects/{id}` | Actualiza nombre, contexto, color o meta semanal. | `200 OK`, `404`, `409` |
| `DELETE` | `/api/subjects/{id}` | Elimina materia, temas y sesiones en cascada. | `204 No Content` o `404` |

### Temas / Hitos (`/api/topics`)
| Método | Ruta | Propósito | Respuesta |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/topics` | Lista temas (filtro opcional `subject_id`) con `days_since_last_touch`, `retrievability_pct`, `in_optimal_window` y `mastery_tier` calculados en vivo. | `200 OK` |
| `POST` | `/api/topics` | Crea un tema dentro de `subject_id` (opcional: `parent_topic_id` para encadenar y `target_exam_date`). | `201 Created`, `404`, `409` |
| `GET` | `/api/topics/{id}` | Detalle del tema con estado DSR, alias fusionados y transferencias asociadas. | `200 OK` o `404` |
| `PUT` | `/api/topics/{id}` | Edita nombre, `parent_topic_id` (validando que no genere ciclo) o `target_exam_date`. | `200 OK`, `400`, `404`, `409` |
| `DELETE` | `/api/topics/{id}` | Elimina un tema (las sesiones conservan historial con `topic_id = NULL`). | `204 No Content` o `404` |
| `GET` | `/api/topics/{id}/recall-status` | Evalúa si procede el micro-chequeo de 30 s antes de iniciar sesión (`show_recall_check`, `days_since_last_touch`, `retrievability_pct`, `in_optimal_window`). | `200 OK` o `404` |
| `POST` | `/api/topics/{id}/merge` | Fusiona `source_topic_id` dentro de `{id}` (misma materia): reasigna sesiones y transferencias, agrega nombre a `merged_aliases`, combina métricas y borra el origen en transacción ACID. | `200 OK`, `400`, `404` |

### Sesiones de Estudio (`/api/sessions`)
| Método | Ruta | Propósito | Respuesta |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/sessions` | Lista sesiones ordenadas descendentemente. Filtros: `subject_id`, `topic_id`, `context`, `ai_delegation_level`, `medium`, `progress_layer`, `date_from`, `date_to`, `search`. | `200 OK` |
| `POST` | `/api/sessions` | Registra sesión: valida `topic_id` obligatorio en `Escuela`/`Certificación`, calcula derivados en `domain.py`, inserta transferencias y actualiza estado DSR de temas. | `201 Created`, `404`, `422` |
| `POST` | `/api/sessions/preview` | Calcula sin persistir: duración, franja, secuencia diaria, capa de progreso, `avatar_xp_earned` y `mastery_xp_earned` para previsualización en vivo. | `200 OK` |
| `GET` | `/api/sessions/{id}` | Obtiene sesión enriquecida con materia, tema y lista de temas transferidos. | `200 OK` o `404` |
| `PUT` | `/api/sessions/{id}` | Edita una sesión y recalcula derivados. | `200 OK`, `404`, `422` |
| `DELETE` | `/api/sessions/{id}` | Elimina una sesión. | `204 No Content` o `404` |
| `GET` | `/api/sessions/export/csv` | Descarga CSV UTF-8 con BOM (`utf-8-sig`) con los mismos filtros activos de `GET /api/sessions`. | `200 OK` (`text/csv`) |

### Analítica del Espejo Visual (`/api/analytics`)
| Método | Ruta | Propósito | Respuesta |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/analytics/summary` | Devuelve KPIs globales + las 5 series estructuradas del Dashboard + métricas base de secuencia y soporte (filtros opcionales: `subject_id`, `context`, `date_from`, `date_to`). | `200 OK` |

---

## 8. Convenciones de Versionado (Git, Conventional Commits y SemVer)

### Formato obligatorio de commits atómicos
```text
<tipo>(<alcance>): <descripción breve en infinitivo y minúsculas>
```

- **Tipos permitidos:** `feat`, `fix`, `build`, `chore`, `docs`, `test`, `refactor`, `style`.
- **Regla de oro:** Un commit = una unidad lógica completa y verificable. Nunca mezcles modelos de BD con cambios visuales ni commits gigantes de "avance final".

### Mapa de Versiones SemVer (`v0.1.0` → `v1.0.0`)

| Etiqueta | Hito de cierre | Estado | Qué garantiza ese punto del historial |
| :--- | :--- | :--- | :--- |
| *(sin tag)* | **Fase 0** | Completada | Repo inicial, `.gitignore`, `.env.example`, documentación base. |
| **`v0.1.0`** | **Fase 1** | Completada | Docker Compose levanta `app` + `db` saludables y `/api/health` responde `200 OK`. |
| **`v0.2.0`** | **Fases 2 y 3** | Pendiente | Dominio puro completo en `domain.py` con pruebas 100% en verde + 4 tablas relacionales en PostgreSQL. |
| **`v0.3.0`** | **Fases 4 y 5** | Pendiente | API REST completa (`/subjects`, `/topics`, `/sessions`, `/analytics`) + pruebas de integración en verde. |
| **`v0.4.0`** | **Fase 6** | Pendiente | Interfaz modular, Motor Dual `Pomodoro → Flow` y las 5 gráficas del Espejo Analítico Visual conectadas. |
| **`v1.0.0`** | **Fases 7 y 8** | Pendiente | Seed idempotente realista, persistencia verificada en Docker y `README.md` listo para entrega. |

> **Sincronización con el código:** Al cerrar cada hito, actualizar `APP_VERSION` en `app/config.py` antes de crear el tag anotado (`git tag -a vX.Y.Z -m "..."`), de modo que Git, `/api/health` y `/docs` muestren siempre la misma versión.

---

## 9. Plan de Implementación Paso a Paso (Fases 0 a 8 → `v1.0.0`)

Sigue los pasos en orden estricto. No marques un paso como completo hasta comprobar su **Criterio de verificación**.

---

### Fase 0: Preparación del Entorno y Repositorio (Completada)

- [x] **Paso 0.1 — Prerrequisitos verificados:** Git, Docker Engine y Docker Compose activos.
- [x] **Paso 0.2 — Higiene del repositorio:** Rama `main`, `.gitignore` (excluyendo `.env`, `.venv/` y `context/`), `.env.example`, `.env` local y `requirements.txt`.
- [x] **Paso 0.3 — Documentación arquitectónica y científica versionada:** `docs/GUIA_DESARROLLO.md`, `docs/GUIA_DESARROLLO_V2.md` y `docs/CONTEXTO_FUENTES.md`.

---

### Fase 1: Infraestructura Contenerizada con Docker y PostgreSQL (Completada — `v0.1.0`)

- [x] **Paso 1.1:** `requirements.txt` con versiones fijadas (`d8e4c84`).
- [x] **Paso 1.2:** `.dockerignore` y `Dockerfile` (`python:3.12-slim`) optimizado por capas (`1090212`).
- [x] **Paso 1.3:** `docker-compose.yml` (`db` + `app` + volumen `studytracker_pgdata` + healthchecks), `app/config.py` (`APP_VERSION = "0.1.0"`) y `app/main.py` mínimo con `GET /api/health` (`12e41b7`, tag **`v0.1.0`**).

---

### Fase 2: Capa de Dominio Pura y Pruebas Unitarias

**Objetivo:** Construir y blindar todo el corazón matemático y pedagógico de StudyTracker antes de tocar SQLAlchemy o FastAPI.

#### Paso 2.1 — Implementar catálogos y funciones puras en `app/domain.py`
- [ ] Crear `app/domain.py` usando **únicamente librería estándar de Python** (`datetime`, `enum`, `math`, `dataclasses`):
  1. **Enumeraciones (`str, Enum`):** `SubjectContext`, `TimerMode`, `DelayedRecallCheck`, `ActivityType`, `StudyMedium`, `PerceivedEffort`, `DailySequenceType`, `ProgressLayer`, `MasteryTier`.
  2. **Tiempo y ritmo circadiano:** `calculate_duration_minutes(start_time, end_time)` (soporta cruce de medianoche; rechaza duración `0`) y `determine_time_slot(start_time)`.
  3. **Modelo DSR simplificado:**
     - `calculate_retrievability(days_since_last_touch, stability_days)`
     - `should_prompt_recall_check(context, days_since_last_touch)`
     - `is_in_optimal_window(days_since_last_touch, stability_days, target_exam_date=None, reference_date=None)`
     - `update_topic_memory_state(stability_days, difficulty, review_count, progress_layer, delayed_recall_check, days_since_last_touch)`
     - `apply_transfer_boost(stability_days, difficulty)`
     - `determine_mastery_tier(stability_days, review_count, mastery_xp)`
  4. **Clasificadores conductuales:**
     - `classify_daily_sequence(day_entries, current_subject_id, current_topic_id)`
     - `classify_progress_layer(activities, ai_delegation_level)`
  5. **Motor de Doble XP y Nivel:**
     - `calculate_anti_cramming_factor(same_topic_daily_block_index)`
     - `calculate_session_xp(...)` → devuelve `SessionXpResult(avatar_xp_earned, mastery_xp_earned)` aplicando el **Candado Anti-Trampa** y el tope diario de fatiga.
     - `xp_required_for_level(level)` ($\text{round}(100 \times L^{1.45})$) y `calculate_level_progress(total_xp)`.
- [ ] **Por qué importa:** Separar las reglas matemáticas de la base de datos permite verificar fórmulas complejas (DSR, anti-*cramming*, candado anti-trampa) en milisegundos y reutilizarlas sin cambios desde la API, el seed y la futura `v2.0.0`.
- [ ] **Criterio de verificación:** `app/domain.py` no tiene ningún `import` de `fastapi`, `sqlalchemy` ni `pydantic`, y puede importarse limpio desde Python (`python -c "import app.domain"`).
- [ ] **Commit sugerido:**
  ```text
  feat(dominio): implementar catálogos, modelo DSR, secuencia diaria, capas y motor de doble XP
  ```

#### Paso 2.2 — Blindar el dominio con pruebas unitarias en `tests/test_domain.py`
- [ ] Crear `tests/test_domain.py` probando casos normales y **casos borde críticos**:
  - Duración normal, cruce de medianoche (`23:10` → `00:25` = `75` min) y rechazo cuando `start_time == end_time`.
  - Límites de franjas horarias (`05:59` Madrugada vs. `06:00` Mañana, `17:59` Tarde vs. `18:00` Noche).
  - Micro-chequeo condicional: `True` en `Escuela`/`Certificación` con $\Delta t \ge 1.0$; `False` si $\Delta t < 1.0$, tema nuevo o `Proyecto Personal`.
  - Accesibilidad $R$ y Ventana Óptima ($0.65 \le R \le 0.90$, además de caso con `target_exam_date`).
  - Actualización DSR: `effortful_ok` produce mayor ganancia de estabilidad $S$ que `good`; `forgot` reduce $S$ con piso mínimo `1.0`; sesiones del mismo día ($\Delta t < 1.0$) no inflan $S$; `apply_transfer_boost` duplica $S$.
  - Secuencia diaria automática: `blocked` (1 tema), `interleaved_related` (2 temas de la misma materia), `interleaved_cross_subject` (2 materias distintas).
  - Capas de progreso: `Nivel 3` siempre cae en `pasivo_delegado`; `recuperacion_activa` + `Nivel 1` cae en `consolidado_generativo`; `ejemplos_resueltos` o `Nivel 2` cae en `construccion_andamiaje`.
  - **Candado Anti-Trampa:** sesiones idénticas con `ai_delegation_level=0` vs. `3` y distinto `perceived_effort` producen **exactamente la misma `avatar_xp_earned`**, mientras `mastery_xp_earned` baja a `0` en `Nivel 3`.
  - Factor anti-*cramming* ($k=1,2 \to 1.00$; $k=3 \to 0.70$; $k=4 \to 0.30$) y tope diario de fatiga para Avatar XP.
  - Curva polinomial de niveles ($0 \to \text{Nv. } 1$, $99 \to \text{Nv. } 1$, $100 \to \text{Nv. } 2$, $373 \to \text{Nv. } 3$) e insignias (`Bronce` → `Cristal`).
- [ ] Ejecutar `pytest` (en tu entorno local y/o dentro del contenedor con `docker compose exec app pytest`).
- [ ] **Por qué importa:** Cada regla pedagógica queda convertida en un contrato ejecutable; cualquier ajuste futuro avisa de inmediato si rompe una propiedad crítica (como el candado anti-trampa).
- [ ] **Criterio de verificación:** `pytest tests/test_domain.py -v` pasa al `100%`.
- [ ] **Commit sugerido:**
  ```text
  test(dominio): añadir pruebas unitarias para DSR, secuencia diaria, capas y doble XP
  ```

---

### Fase 3: Persistencia Relacional de 3 Niveles con SQLAlchemy y PostgreSQL

**Objetivo:** Conectar la aplicación a PostgreSQL, crear las 4 tablas normalizadas con sus restricciones `CHECK`/claves foráneas y verificar su existencia física con `psql`.

#### Paso 3.1 — Conexión SQLAlchemy (`app/database.py`) y healthcheck real
- [ ] Crear `app/database.py` con:
  - `engine = create_engine(settings.database_url, pool_pre_ping=True)`
  - `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)`
  - `class Base(DeclarativeBase): pass`
  - Dependencia `get_db()` con `try / yield / finally: db.close()`.
- [ ] Actualizar `GET /api/health` en `app/main.py` para ejecutar `SELECT 1` contra PostgreSQL y devolver `{"status": "ok", "database": "connected", "version": APP_VERSION}` o HTTP `503` si falla la conexión.
- [ ] **Por qué importa:** `pool_pre_ping=True` recupera conexiones cortadas automáticamente y un healthcheck real garantiza que Docker solo marque `app` como saludable si realmente habla con PostgreSQL.
- [ ] **Criterio de verificación:** Tras reconstruir `app` (`docker compose up -d --build`), `GET http://localhost:8000/api/health` devuelve `"database": "connected"`.
- [ ] **Commit sugerido:**
  ```text
  feat(db): configurar conexión SQLAlchemy y verificación real de PostgreSQL en healthcheck
  ```

#### Paso 3.2 — Definir modelos ORM en `app/models.py` y crear tablas en `lifespan`
- [ ] Crear `app/models.py` implementando las 4 tablas de la Sección 5 con SQLAlchemy 2.0 (`Mapped`, `mapped_column`):
  - `Subject` (`subjects`)
  - `Topic` (`topics`) con auto-referencia `parent_topic_id`, `merged_aliases` (`JSONB`), campos DSR y `UniqueConstraint("subject_id", "name")`.
  - `StudySession` (`study_sessions`) con campos pre-sesión, motor dual, post-sesión (`activities` `JSONB`), derivados, `experimental_modules` (`JSONB`) y `CheckConstraint` en todos los rangos críticos.
  - `SessionAppliedTopic` (`session_applied_topics`) como tabla puente N:M entre `study_sessions` y `topics`.
- [ ] Configurar `lifespan` en `app/main.py` ejecutando `Base.metadata.create_all(bind=engine)` al arrancar.
- [ ] Actualizar `APP_VERSION = "0.2.0"` en `app/config.py`.
- [ ] **Por qué importa:** Definir restricciones y claves foráneas directamente en PostgreSQL protege la integridad de los datos incluso frente a scripts externos o errores de la API.
- [ ] **Criterio de verificación:** Al levantar el stack y ejecutar `docker compose exec db psql -U studytracker -d studytracker_db -c "\dt"`, aparecen las 4 tablas (`subjects`, `topics`, `study_sessions`, `session_applied_topics`), y `\d study_sessions` muestra los índices y `CHECK constraints`. Además `pytest` dentro del contenedor sigue al `100%`.
- [ ] **Commit sugerido y tag de hito:**
  ```text
  feat(db): definir modelos relacionales Subject, Topic, StudySession y transferencias
  ```
  ```bash
  git tag -a v0.2.0 -m "Hito v0.2.0: dominio puro probado y esquema relacional de 3 niveles en PostgreSQL"
  ```

---

### Fase 4: Contratos Pydantic y API REST (Materias, Temas y Sesiones)

**Objetivo:** Exponer la API REST completa, autoprobadable desde `/docs`, con validaciones de negocio y pruebas de integración.

#### Paso 4.1 — Contratos de entrada y salida en `app/schemas.py`
- [ ] Crear `app/schemas.py` separando esquemas de entrada, actualización y respuesta:
  - **Materias:** `SubjectCreate`, `SubjectUpdate`, `SubjectResponse`, `SubjectSummaryResponse`.
  - **Temas:** `TopicCreate`, `TopicUpdate`, `TopicMergeRequest`, `TopicRecallStatusResponse`, `TopicResponse`.
  - **Sesiones:** `SessionCreate`, `SessionUpdate`, `SessionPreviewRequest`, `SessionPreviewResponse`, `SessionResponse`.
  - **Analítica:** `AnalyticsSummaryResponse` y sub-esquemas tipados para cada una de las 5 gráficas + métricas de secuencia/soporte.
- [ ] Validadores Pydantic obligatorios (`@field_validator` / `@model_validator`):
  - `color` con regex `^#[0-9A-Fa-f]{6}$`.
  - `activities`: lista no vacía de `1` a `2` elementos únicos pertenecientes a `ActivityType`.
  - `start_time != end_time`.
  - `ai_delegation_level` en `0..3`, `energy_level` en `1..5`.
- [ ] **Por qué importa:** Evita vulnerabilidades de asignación masiva (*mass assignment*) y produce errores HTTP `422` claros cuando el cliente envía datos fuera de contrato.
- [ ] **Criterio de verificación:** El módulo importa sin advertencias de Pydantic v2 y rechaza listas de 0 o 3 actividades o colores inválidos.
- [ ] **Commit sugerido:**
  ```text
  feat(api): definir esquemas Pydantic para materias, temas, sesiones y analítica
  ```

#### Paso 4.2 — CRUD de Materias y Proyectos (`app/routers/subjects.py`)
- [ ] Implementar los 5 endpoints de `/api/subjects` y registrar el router en `app/main.py`.
- [ ] Capturar `IntegrityError` por nombre duplicado devolviendo `409 Conflict` con detalle claro.
- [ ] En `GET /api/subjects`, devolver por cada materia: `topic_count`, `session_count`, `total_hours`, `consolidated_hours` y `brain_first_rate_pct`.
- [ ] **Criterio de verificación:** En `/docs` se crea una materia, se intenta duplicar (`409`), se edita su meta semanal y se elimina (`204`).
- [ ] **Commit sugerido:**
  ```text
  feat(materias): implementar CRUD y estadísticas agregadas por materia
  ```

#### Paso 4.3 — CRUD de Temas, Estado de Recuerdo y Fusión (`app/routers/topics.py`)
- [ ] Implementar `/api/topics` (`GET`, `POST`, `GET/{id}`, `PUT/{id}`, `DELETE/{id}`), `GET /api/topics/{id}/recall-status` y `POST /api/topics/{id}/merge`.
- [ ] En `PUT /api/topics/{id}`, validar que `parent_topic_id` pertenezca a la misma materia y no cree un ciclo (`topic.id == parent_topic_id` ni ancestro circular).
- [ ] En `POST /api/topics/{id}/merge`:
  1. Validar que `source_topic_id != id` y que ambos pertenezcan a la misma materia.
  2. Reasignar `study_sessions.topic_id` del origen al destino.
  3. Reasignar `session_applied_topics.topic_id` evitando violaciones de clave primaria compuesta si ya existía el enlace.
  4. Fusionar `merged_aliases` agregando `source.name` y sus alias previos (sin duplicados).
  5. Sumar `review_count` y `mastery_xp`, conservar la fecha `last_reviewed_at` más reciente, recalcular `mastery_tier` y eliminar el tema origen dentro de la misma transacción.
- [ ] **Por qué importa:** Resuelve la rigidez de taxonomías en la vida real (*"Riemann"* vs. *"Sumas de Riemann"*) sin perder historial ni romper claves foráneas.
- [ ] **Criterio de verificación:** Desde `/docs` se crean dos temas, se consulta `recall-status`, se fusionan y se comprueba que las sesiones migraron al tema destino y `merged_aliases` conserva el nombre absorbido.
- [ ] **Commit sugerido:**
  ```text
  feat(temas): implementar CRUD de temas, estado de recuerdo diferido y fusión transaccional
  ```

#### Paso 4.4 — CRUD de Sesiones, Previsualización y Exportación CSV (`app/routers/sessions.py`)
- [ ] Implementar `/api/sessions`, `POST /api/sessions/preview` y `GET /api/sessions/export/csv`.
- [ ] Al crear una sesión (`POST /api/sessions`):
  1. Verificar que `subject_id` existe (`404` si no).
  2. Si `subject.context` es `Escuela` o `Certificación`, exigir `topic_id` (`422` si falta); si se provee `topic_id`, verificar que pertenezca a `subject_id`.
  3. Consultar sesiones del mismo día (`session_date`) para calcular `daily_sequence_type`, `same_topic_daily_block_index` ($k$), minutos acumulados del día (tope de fatiga) y si ya se otorgó el bono diario de entrelazado.
  4. Consultar `topic.last_reviewed_at` para calcular `days_since_last_touch` ($\Delta t$) y `was_in_optimal_window`.
  5. Invocar `app/domain.py` para obtener `duration_minutes`, `time_slot`, `progress_layer`, `avatar_xp_earned`, `mastery_xp_earned` y nuevo estado DSR del tema.
  6. Guardar `StudySession`, insertar registros en `session_applied_topics` (aplicando `apply_transfer_boost` y `+40` `mastery_xp` a cada tema transferido) y actualizar `Topic` en una sola transacción `db.commit()`.
- [ ] Implementar `GET /api/sessions/export/csv` con `utf-8-sig` (BOM para Excel) y encabezados claros.
- [ ] **Por qué importa:** Centralizar esta orquestación en una sola transacción ACID asegura que nunca exista una sesión guardada con un tema desactualizado.
- [ ] **Criterio de verificación:** Desde `/docs` se crea una sesión en una materia de `Escuela`, se comprueba el cálculo automático de secuencia, capa, Doble XP y actualización de `topics.estimated_stability_days`, y el CSV se descarga correctamente.
- [ ] **Commit sugerido:**
  ```text
  feat(sesiones): implementar CRUD de sesiones, transferencia aplicada, preview y exportación CSV
  ```

---

### Fase 5: Motor Analítico y Agregaciones del Espejo Visual

**Objetivo:** Concentrar las consultas agregadas en el backend para alimentar las 5 visualizaciones del Dashboard de manera rápida, exacta y tolerante a base de datos vacía.

#### Paso 5.1 — Endpoint analítico unificado (`app/routers/analytics.py`)
- [ ] Implementar `GET /api/analytics/summary` (filtros opcionales: `subject_id`, `context`, `date_from`, `date_to`) devolviendo:
  1. **`kpis`:** `total_hours`, `consolidated_hours`, `total_sessions`, `brain_first_rate_pct` (`%` sesiones en Nivel `0`–`1`), `delayed_retention_rate_pct` (`%` revisitas `good`/`effortful_ok` + transferencias), `weekly_consistency` (`active_days_this_week`, `weekly_days_goal=4`), `avatar_progress` (nivel, XP total, progreso `%`), `total_mastery_xp`.
  2. **`heatmap_time_energy` (Gráfica 1):** Celdas `(energy_level 1–5, time_slot)` con `avg_duration_minutes`, `flow_rate_pct` (`%` en `pomodoro_to_flow`) y `session_count`.
  3. **`optimal_review_map` (Gráfica 2):** Temas activos de `Escuela` y `Certificación` con `topic_id`, `topic_name`, `subject_name`, `subject_color`, `days_since_last_touch`, `stability_days`, `retrievability_pct` ($0\text{–}100$), `in_optimal_window` y `mastery_tier`.
  4. **`fluency_vs_retention_by_method` (Gráfica 3 — Dumbbell):** Para cada `ActivityType`, porcentaje de sesiones sentidas como `fluida` en $t_0$ frente al porcentaje de retención real (`good`/`effortful_ok`) al retomar ese mismo tema $\ge 1$ día después, más tamaño de muestra `n_sessions` y `n_revisits`.
  5. **`ai_agency_by_subject` y `ai_agency_weekly` (Gráfica 4 — 100% Stacked Bar):** Porcentajes reales (`level_0_pct` a `level_3_pct`) y minutos por materia y por semana ISO.
  6. **`progress_accumulation_weekly` (Gráfica 5):** Horas semanales apiladas en `consolidado_generativo`, `construccion_andamiaje` y `pasivo_delegado`.
  7. **`sequence_and_medium_summary`:** Comparativa de tasa de retención diferida por `daily_sequence_type` y por `medium` (con tamaño de muestra $n$, dejando listo el insumo para el Laboratorio v2.0).
- [ ] Garantizar manejo limpio de **BD vacía** (ceros, `null` donde no haya denominador y listas vacías; nunca `ZeroDivisionError`).
- [ ] Registrar el router en `app/main.py`.
- [ ] **Criterio de verificación:** `GET /api/analytics/summary` devuelve `200 OK` tanto sin registros como tras crear varias sesiones, y las sumas de horas y porcentajes de niveles IA suman `100%` por materia.
- [ ] **Commit sugerido:**
  ```text
  feat(analitica): implementar endpoint unificado para KPIs y las 5 visualizaciones del dashboard
  ```

#### Paso 5.2 — Pruebas de integración de la API (`tests/test_api.py`) y cierre de `v0.3.0`
- [ ] Crear `tests/test_api.py` usando `TestClient` / `httpx` sobre una base de datos de pruebas aislada (o transacciones con rollback) cubriendo:
  - Ciclo completo de `/api/subjects` (incluyendo `409` duplicado).
  - Ciclo completo de `/api/topics`: creación, encadenado, detección de ciclos (`400`), `recall-status` y `merge` verificando migración de sesiones y alias.
  - Ciclo completo de `/api/sessions`: validación de `topic_id` obligatorio en `Escuela`, cálculo de `daily_sequence_type`, actualización DSR del tema, transferencia aplicada (`+40` mastery XP al tema origen), `preview` y `export/csv`.
  - `/api/analytics/summary` vacío y con datos poblados (verificando la brecha de *Sensación vs. Retención* y las proporciones de Niveles 0–3).
- [ ] Actualizar `APP_VERSION = "0.3.0"` en `app/config.py`.
- [ ] **Criterio de verificación:** `docker compose exec app pytest -v` pasa al `100%` (tanto `test_domain.py` como `test_api.py`).
- [ ] **Commit sugerido y tag de hito:**
  ```text
  test(api): añadir pruebas de integración para materias, temas, sesiones y analítica
  ```
  ```bash
  git tag -a v0.3.0 -m "Hito v0.3.0: API REST completa y motor analítico probados"
  ```

---

### Fase 6: Interfaz Web Modular, Motor Dual de Tiempo y 5 Gráficas Munzner

**Objetivo:** Construir el **Espejo Analítico Visual** y el protocolo de captura `< 15 s` sin mezclar lógica en un solo archivo gigante.

#### Paso 6.1 — Servir archivos estáticos y construir el esqueleto HTML/CSS
- [ ] Montar `/static` en `app/main.py` y servir `app/static/index.html` en `GET /`.
- [ ] Crear `app/static/index.html` (Tailwind CSS CDN + Chart.js CDN + `<script type="module" src="/static/js/app.js"></script>`) y `app/static/css/styles.css`:
  - **Barra superior:** Identidad **StudyTracker**, badge de Nivel de Avatar + barra de progreso polinomial, indicador de Consistencia Semanal (`X / 4 días`), widget compacto del **Motor Dual de Tiempo** (`Pomodoro` / `Libre` + botón `[Interrupción]`), botón **"Registrar Sesión"** y acceso a `/docs`.
  - **Franja de 5 tarjetas KPI:** Horas Consolidadas vs. Brutas, Tasa *Brain-First*, Retención Diferida Real, Consistencia Semanal y Maestría Total.
  - **Navegación por 3 pestañas limpias:** `Dashboard` (las 5 visualizaciones), `Sesiones` (tabla filtrable + CSV) y `Materias y Temas` (jerarquía de 3 niveles con acciones de Crear, Encadenar y Fusionar).
  - **Modales dedicados:**
    - Modal de **Inicio / Pre-sesión** (`Contexto` → `Materia` → `Tema`, selector `1–5` de energía y tarjeta condicional del **Micro-chequeo de 30 s** si `/recall-status` indica `show_recall_check: true`).
    - Modal de **Cierre / Post-sesión (< 15 s)**: 1–2 chips de actividad, toggle `Papel + pantalla` vs `Solo pantalla`, selector discreto `Nivel 0–3` de IA, 1 toque de esfuerzo percibido, selector opcional de Transferencia Aplicada y píldoras de **previsualización en vivo** (`Avatar XP`, `Maestría XP`, `Capa`).
    - Modal de **Materia**, Modal de **Tema** y Modal de **Fusionar Temas**.
- [ ] **Criterio de verificación:** `http://localhost:8000` carga sin errores en consola, responde bien en escritorio y pantalla dividida.
- [ ] **Commit sugerido:**
  ```text
  feat(ui): estructurar interfaz responsiva del espejo analítico y modales de captura rápida
  ```

#### Paso 6.2 — Cliente HTTP centralizado (`app/static/js/api.js`)
- [ ] Encapsular todas las llamadas `fetch` (`/api/subjects`, `/api/topics`, `/api/topics/{id}/recall-status`, `/api/topics/{id}/merge`, `/api/sessions`, `/api/sessions/preview`, `/api/analytics/summary`).
- [ ] Centralizar manejo de respuestas `204` y extracción de mensajes de error FastAPI (`detail`).
- [ ] **Criterio de verificación:** Ningún otro archivo JS construye URLs `/api/*` directamente.
- [ ] **Commit sugerido:**
  ```text
  feat(ui): implementar cliente HTTP centralizado para materias, temas, sesiones y analítica
  ```

#### Paso 6.3 — Motor Dual de Tiempo (`app/static/js/timer.js`)
- [ ] Implementar en `app/static/js/timer.js`:
  - Modo **Pomodoro** (25 min configurables) y **Cronómetro Libre**.
  - **Transición `Pomodoro` → `Flow`:** al completar los 25 min, mostrar aviso no intrusivo con 2 botones: `[Tomar descanso 5 min]` o `[Seguir en Flow]` (cambia `timer_mode` a `pomodoro_to_flow` y continúa contando sin interrumpir).
  - Botón discreto `[Interrupción]` que incrementa `interruptions_count` sin abrir modales.
  - Descuento limpio de pausas y disparo del callback de cierre abriendo el modal Post-sesión con `start_time`, `end_time`, `timer_mode`, `breaks_taken` e `interruptions_count` prellenados.
- [ ] **Por qué importa:** Evita romper la memoria de trabajo en momentos de concentración profunda y captura `Pomodoro -> Flow` e interrupciones de forma objetiva.
- [ ] **Criterio de verificación:** Probar arranque Pomodoro (con duración corta de prueba o botón de salto), transición a Flow, 2 clics en `[Interrupción]` y cierre: el modal recibe los valores exactos sin fugas de `setInterval`.
- [ ] **Commit sugerido:**
  ```text
  feat(ui): implementar motor dual Pomodoro a Flow, cronómetro libre y contador de interrupciones
  ```

#### Paso 6.4 — Las 5 Visualizaciones del Espejo Analítico Visual (`app/static/js/charts.js`)
- [ ] Implementar en `app/static/js/charts.js` con destrucción segura de instancias previas y estados vacíos claros:
  1. **Mapa de Calor Horario × Energía y Tasa de Flow:** Matriz 2D (`Energía 1–5` × `Madrugada/Mañana/Tarde/Noche`) renderizada en cuadrícula semántica HTML/CSS o Canvas con escala de luminancia secuencial y tooltip de duración promedio y `% Flow`.
  2. **Mapa de Ventana Óptima de Repaso (*Strip / Dot Plot* horizontal):** Chart.js `scatter` con eje $X$ de desgaste/accesibilidad (`100%` izquierda → `0%` derecha), color por materia y **franja vertical sombreada central** (`65%–90%`, *"Ventana Óptima"*) dibujada con plugin ligero de Chart.js.
  3. **Comparador "Sensación Inmediata vs. Retención Real" (*Dumbbell Plot* pareado):** Chart.js `scatter` + plugin conector horizontal entre punto A (`% Fluida hoy`) y punto B (`% Retención diferida`), con banda vertical sutil en `60%–75%`.
  4. **Radiografía de Agencia e IA (*100% Stacked Bar*):** Barras horizontales apiladas al `100%` por materia (con toggle a vista semanal), paleta ordenada de 4 tonos (`Nivel 0` → `Nivel 3`) y **línea vertical de referencia en `60%`** (meta *Brain-First*).
  5. **Acumulación de Progreso: Volumen Bruto vs. Consolidado:** Barras o área apilada temporal en 3 capas (`Consolidado/Generativo`, `Construcción/Andamiaje`, `Pasivo/Delegado Nivel 3`).
- [ ] **Por qué importa:** Respeta fielmente la jerarquía perceptiva de Munzner (posición y longitud sobre ángulos/pasteles) y muestra líneas de referencia sin coaching textual.
- [ ] **Criterio de verificación:** Las 5 visualizaciones renderizan limpiamente con tooltips precisos, franjas de referencia visibles y sin superposición al aplicar filtros.
- [ ] **Commit sugerido:**
  ```text
  feat(ui): implementar las 5 visualizaciones del espejo analítico con Chart.js
  ```

#### Paso 6.5 — Orquestador de interfaz y cierre de `v0.4.0` (`app/static/js/app.js`)
- [ ] Conectar `api.js`, `timer.js` y `charts.js` en `app/static/js/app.js`:
  - Carga inicial y sincronización de filtros globales (`Contexto`, `Materia`, rango de fechas).
  - Flujo Pre-sesión consultando `GET /api/topics/{id}/recall-status` para mostrar u ocultar automáticamente el micro-chequeo de 30 s.
  - Flujo Post-sesión con selección de 1–2 chips, previsualización en vivo (`POST /api/sessions/preview` con *debounce* de `250 ms`) y registro de Transferencia Aplicada.
  - Gestión de Materias y Temas (crear, editar, encadenar `Viene de...`, fusionar temas con confirmación clara) + tabla filtrable de Sesiones + descarga CSV + notificaciones *toast*.
- [ ] Actualizar `APP_VERSION = "0.4.0"` en `app/config.py`.
- [ ] **Criterio de verificación:** Todos los flujos CRUD y las 5 gráficas se actualizan de extremo a extremo desde el navegador sin recargar y sin errores en consola.
- [ ] **Commit sugerido y tag de hito:**
  ```text
  feat(ui): conectar flujos CRUD, micro-chequeo condicional, fusión de temas y gráficas en app.js
  ```
  ```bash
  git tag -a v0.4.0 -m "Hito v0.4.0: interfaz modular, motor Pomodoro a Flow y 5 gráficas analíticas"
  ```

---

### Fase 7: Carga de Datos Iniciales (Seed), Exportación y Persistencia Docker

**Objetivo:** Garantizar que cualquier evaluador o usuario nuevo obtenga una demostración realista al primer arranque y comprobar persistencia real con volúmenes Docker.

#### Paso 7.1 — Datos realistas de muestra y carga idempotente (`data/seed_example.json` y `app/seed.py`)
- [ ] Crear `data/seed_example.json` con un historial realista de 3–4 semanas que ejerza **todos los patrones del Blueprint**:
  - 4 materias cubriendo los 4 contextos (`Cálculo II` en `Escuela`, `AWS Cloud Practitioner` en `Certificación`, `StudyTracker App` en `Proyecto Personal`, `Diseño de Visualizaciones` en `Interés Libre`).
  - 8–10 temas con encadenado (`Suma de Riemann` → `Integral Definida`), al menos una fusión/alias y fechas variadas para poblar el **Mapa de Ventana Óptima** (algunos recién vistos, varios en la franja `65%–90%`, algunos en riesgo).
  - 25–30 sesiones con variedad de horarios, energía `1–5`, `Pomodoro -> Flow`, `Papel + pantalla` vs `Solo pantalla`, Niveles IA `0–3`, revisitas con micro-chequeos (mostrando el contraste real entre `Pasiva` fluida pero baja retención vs `Recuperación Activa` retadora pero alta retención) y al menos 2 transferencias aplicadas entre materias.
- [ ] Crear `app/seed.py` **idempotente**: si `subjects` ya contiene filas, no hace nada; si está vacía y `AUTO_SEED=true`, carga todo pasando por `app/domain.py` para garantizar consistencia matemática total.
- [ ] Invocar `seed_initial_data()` en el `lifespan` de `app/main.py` después de `create_all`.
- [ ] **Criterio de verificación:** Al levantar con volumen limpio (`docker compose down -v && docker compose up -d --build`), las 5 gráficas del Dashboard muestran datos ricos de inmediato; al reiniciar (`docker compose restart app`), el conteo de filas no se duplica.
- [ ] **Commit sugerido:**
  ```text
  feat(seed): añadir conjunto realista de muestra y carga inicial idempotente
  ```

#### Paso 7.2 — Verificación real de persistencia de volúmenes Docker
- [ ] Registrar una sesión nueva desde el navegador.
- [ ] Ejecutar `docker compose down` (sin `-v`) y volver a levantar con `docker compose up -d`.
- [ ] Confirmar que la sesión recién creada sigue intacta tanto en la interfaz como en `psql`.
- [ ] **Criterio de verificación:** Los datos sobreviven a la destrucción y recreación de contenedores gracias al volumen `studytracker_pgdata`.

---

### Fase 8: Verificación Integral, Documentación y Liberación `v1.0.0`

**Objetivo:** Dejar el repositorio listo para presentación, evaluación académica y despliegue reproducible en un comando.

#### Paso 8.1 — Actualizar `README.md` de producción
- [ ] Actualizar `README.md` con:
  - Resumen del proyecto, principios del Espejo Analítico Visual y enlace a `docs/CONTEXTO_FUENTES.md`, `docs/GUIA_DESARROLLO.md` y `docs/GUIA_DESARROLLO_V2.md`.
  - Diagrama de arquitectura (Mermaid).
  - Inicio rápido en 3 pasos (`cp .env.example .env`, `docker compose up -d --build`, abrir `http://localhost:8000` y `/docs`).
  - Tabla resumida de endpoints y comandos útiles (`pytest`, `psql`, `logs`, limpieza de volumen).
- [ ] **Commit sugerido:**
  ```text
  docs(readme): documentar arquitectura final v1.0.0, endpoints y guía de ejecución Docker
  ```

#### Paso 8.2 — Checklist final de calidad y liberación `v1.0.0`
- [ ] Verificar `git status` limpio y confirmar que `.env` y `context/` siguen fuera del repositorio.
- [ ] Actualizar `APP_VERSION = "1.0.0"` en `app/config.py`, reconstruir imagen y correr `docker compose exec app pytest -v` (100% en verde).
- [ ] Probar manualmente las 3 pestañas, el motor `Pomodoro → Flow`, el micro-chequeo condicional, la fusión de temas, las 5 gráficas y la exportación CSV.
- [ ] Capturar las pantallas limpias necesarias para el documento PDF de entrega.
- [ ] **Commit y tag de lanzamiento:**
  ```text
  chore(release): preparar versión estable v1.0.0
  ```
  ```bash
  git tag -a v1.0.0 -m "Lanzamiento estable StudyTracker v1.0.0: núcleo analítico, motor dual y espejo visual"
  ```

---

## 10. Glosario de Conceptos Fundamentales

- **Contenedor / Imagen / Volumen Docker:** La *imagen* es la plantilla inmutable de la app; el *contenedor* es su instancia efímera en ejecución; el *volumen* (`studytracker_pgdata`) almacena los datos de PostgreSQL fuera del contenedor para que sobrevivan reinicios.
- **Espejo Analítico Visual (*Human-in-the-Loop*):** Enfoque de visualización que muestra líneas y franjas de referencia objetivas para que el usuario detecte patrones sin sermones automáticos.
- **Modelo DSR ($D$, $S$, $R$):** Representación de memoria por tema basada en *Dificultad* empírica, *Estabilidad* en días y *Accesibilidad* estimada ($R = e^{-\Delta t / S}$).
- **Candado Anti-Trampa:** Garantía arquitectónica por la cual reportar olvido, fricción o uso de IA `Nivel 3` jamás penaliza la XP de hábito/Avatar, eliminando el incentivo a falsear el historial.
- **Anti-Cramming ($D_{\text{cram}}(k)$):** Factor decreciente aplicado a la XP de Maestría a partir del tercer bloque en un mismo día sobre el mismo tema, incentivando el espaciado entre días con sueño intermedio.
- **Transacción ACID:** Conjunto de operaciones SQL (ej. crear sesión + enlazar transferencias + actualizar estabilidad del tema) que se confirman todas juntas o se revierten por completo ante cualquier fallo.
- **Idempotencia:** Propiedad por la cual ejecutar el script de carga inicial múltiples veces produce siempre el mismo estado sin duplicar filas.
- **Commit atómico:** Registro de Git que encierra una única unidad lógica completa y verificable.
