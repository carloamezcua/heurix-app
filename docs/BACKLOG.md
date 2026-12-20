# Backlog e Historias de Usuario — Evolución del Proyecto

**Rama de trabajo:** `dev` (`heurix-app/dev/`)  
**Última actualización:** 2026-12-20  
**Identidad objetivo:** Estudio + Trabajo intelectual/proyectos bajo un mismo techo coherente (foco, trabajo profundo vs. superficial, fragmentación, energía y ritmo circadiano).

> **Convención de estados:**  
> `[ ]` Pendiente · `[~]` En curso · `[x]` Hecho · `[?]` Por investigar/definir

---

## Entornos de trabajo acordados

| Entorno | Rama | Carpeta | Puertos | `AUTO_SEED` | Uso |
|---|---|---|---|---|---|
| **Uso diario (Estable)** | `main` (`v2.0.5`) | `heurix-app/stable/` | `:8080` / `:5432` | `false` | Registro real diario (Estudio + Trabajo + Etiquetas + Deuda Cognitiva + Gamificación Ética + Pausas + Ciclos 3:1 + Pulido Diario + Pulido UX/Barra Lateral + Analítica Transversal) |
| **Prueba / Desarrollo** | `dev` | `heurix-app/dev/` | `:8081` / `:5433` | `true` | Experimentación, pruebas de migración, nuevas gráficas y documentación |

---

## Fase 0 — Cimientos, Investigación e Identidad *(Completada)*

### `[x]` HU-001 · Entorno `dev` aislado en paralelo al estable
**Como** usuario y desarrollador del proyecto,  
**quiero** correr una instancia de prueba aislada (`:8081`, volumen propio de PostgreSQL) separada de mi instancia estable de uso diario (`:8080`),  
**para** experimentar y construir nuevas versiones sin riesgo de romper ni mezclar mis datos reales.

- **Criterios de aceptación:**
  - `main` permanece intacto y con `git status` limpio.
  - `dev` vive en `heurix-app/dev/` (`git worktree`) sin `container_name` fijos en `docker-compose.yml`.
  - `main` arranca en blanco (`AUTO_SEED=false`) y `dev` arranca con datos de prueba (`AUTO_SEED=true`).

---

### `[x]` HU-002 · Investigación de Trabajo intelectual, Energía e IA en proyectos
**Como** usuario que quiere descubrir patrones reales de su tiempo y energía,  
**quiero** investigar y documentar en `docs/CONTEXTO_FUENTES_TRABAJO.md` qué preguntas quiero responder y qué indicadores tienen respaldo antes de diseñar tablas nuevas,  
**para** evitar capturar datos inútiles o aplicar reglas de estudio que no tienen sentido en trabajo/desarrollo.

- **Decisiones cerradas (Sección 4):**
  1. Esquema `< 15 s` en `work`: reutiliza `study_sessions` + añade `subjects.tracking_mode`, `work_block_type` y `post_energy_level` (opcional, para medir $\Delta E$).
  2. Etiquetado híbrido sin fatiga: catálogo fijo de 7 actividades claras + etiquetas transversales libres (`tags` / `session_tags`) normalizadas con autocompletado.
  3. Política IA/XP (SDT): escala `0–3` basada en verificación/comprensión humana, `mastery_xp = 0` en trabajo y Honestidad Protegida sin rachas punitivas.
  4. Dashboard sin duplicaciones: filtro `Estudio | Trabajo | Todo`, reutilizando *Mapa Circadiano* y *Radiografía IA*, + solo 2 gráficas nuevas (*Impacto de Fragmentación* y *Curva de Saturación y Drenaje Diario*).
- **Documento asociado:** `docs/CONTEXTO_FUENTES_TRABAJO.md`

---

### `[x]` HU-003 · Rebranding e identidad comercializable
**Como** creador del producto,  
**quiero** explorar y definir un nuevo nombre e identidad propia que no encasille la app solo en "estudio",  
**para** que refleje su alcance real (estudio + trabajo intelectual/proyectos) y tenga potencial comercial a futuro.

- **Decisión aprobada:** **Heurix (`HX`)** — *Espejo analítico para el aprendizaje profundo y el trabajo intelectual*, con terminología adaptativa en UI (`Materia → Tema` en `study`; `Proyecto → Tarea / Hito` en `work`) y aplicación técnica por capas en `HU-011`.
- **Documento asociado:** `docs/DECISION_REBRANDING.md`

---

## Horizonte `v1.1` — Modo Trabajo + Etiquetas + Base segura *(Publicado en `main` — `v1.1.0`)*

### `[x]` HU-004 · Migraciones reales con Alembic
**Como** desarrollador,  
**quiero** introducir Alembic antes de agregar columnas o tablas nuevas,  
**para** evolucionar bases de datos existentes de forma segura y reversible sin depender únicamente de `Base.metadata.create_all()`.

- **Implementado:** `alembic.ini`, `alembic/env.py`, migración base `0001_initial_schema` y `app/migrations.py` (`run_migrations()` con sellado automático `stamp` para bases v1.0 existentes + `upgrade head` al arrancar). Verificado con `alembic check` sin drift, ciclo `downgrade base → upgrade head` y 47/47 pruebas en verde.
- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`, `docs/archivo/PROPUESTA_MODO_TRABAJO_GENERAL.md`.

---

### `[x]` HU-005 · Modo Trabajo por materia/proyecto (`tracking_mode = study | work`)
**Como** usuario que registra trabajo en proyectos (p. ej. desarrollo de software en vacaciones),  
**quiero** marcar una materia/proyecto en modo `Trabajo`,  
**para** capturar sesiones con los indicadores definidos en `HU-002`, sin que me exija métricas de memoria/recall ni me penalice por usar agentes de IA de forma productiva.

- **Implementado:** Migración `0002_work_tracking_mode` (`subjects.tracking_mode`, `study_sessions.work_block_type`, `post_energy_level` y `medium` opcional), catálogo fijo de 7 actividades de trabajo, escala IA `0–3` de verificación humana con Honestidad Protegida (`mastery_xp = 0`, `avatar_xp` con tope ~4 h/día), pista *ready-to-resume* al marcar `Me atoré`, aislamiento de métricas DSR y **Capa 1 del rebranding a Heurix (`HX`)** aplicada en UI, FastAPI y `README.md`. Verificado con `alembic check` y 51/51 pruebas en verde.
- **Dependencias:** `HU-002` (modelo de indicadores y regla de XP/IA) y `HU-004` (Alembic).
- **Referencia previa:** `docs/archivo/PROPUESTA_MODO_TRABAJO_GENERAL.md` (Opción C), `docs/CONTEXTO_FUENTES_TRABAJO.md` (§4).

---

### `[x]` HU-006 · Sistema de Etiquetas y analítica de patrones de tiempo/energía
**Como** usuario,  
**quiero** etiquetar mis sesiones y filtrar el dashboard (`Estudio | Trabajo | Todo`),  
**para** descubrir cómo se distribuyen mi tiempo, energía, flujo e interrupciones a través de proyectos y tipos de actividad.

- **Implementado:** Migración `0003_tags` (`tags`, `session_tags`), normalización de slugs (`normalize_tag_slug`), router `/api/tags`, captura rápida de `#tags` con autocompletado y sugerencias frecuentes en modal de sesión, filtro global `Todo | Estudio | Trabajo` + `# Etiqueta`, adaptación sin duplicación de *Mapa Circadiano* y *Radiografía de Agencia e IA*, y las 2 nuevas gráficas de Trabajo (*Impacto de la Fragmentación* y *Curva de Saturación y Drenaje Diario* con referencias en 4h y 6h). Verificado con `alembic check`, ciclo `downgrade/upgrade` y 53/53 pruebas en verde.
- **Dependencias:** `HU-002` y `HU-005`.

---

### `[x]` HU-012 · Lanzador de escritorio Linux (`HX` en Dock) con arranque bajo demanda (Opción B)
**Como** usuario diario de Heurix en Linux,  
**quiero** contar con un icono propio (`HX`, tema Tokyo Night) en mi menú de aplicaciones y anclable al Dock que levante `heurix-app/stable/` bajo demanda,  
**para** abrir Heurix en un clic tras reiniciar la computadora sin usar la terminal ni dejar contenedores consumiendo RAM cuando no la uso.

- **Implementado:** Icono oficial `HX` (*Tokyo Night*, PNG con transparencia en `app/static/img/heurix-icon.png`, `heurix-favicon.png` y `heurix-desktop-icon.png`), integración de favicon (`/favicon.ico` + `<link rel="icon">`) y logo en el header de `index.html`, script lanzador bajo demanda (`scripts/desktop/heurix-launcher.sh` con verificación rápida de `/api/health`, candado `flock`, notificaciones `notify-send`, apertura en Firefox y opción `--stop` para liberar RAM) e instalador sin `sudo` (`scripts/desktop/install-desktop-launcher.sh`) con acción de clic derecho *"Detener Heurix (liberar RAM)"* en `~/.local/share/applications/heurix.desktop`.

---

## Horizonte `v1.1.1` — Estabilización crítica *(Publicado en `main` — `v1.1.1`)*

### `[x]` HU-013 · Integridad de datos (recálculo DSR/XP), zona horaria local e invariantes
**Como** usuario diario de Heurix en `stable/`,  
**quiero** que borrar, editar o registrar sesiones pasadas mantenga consistentes las métricas DSR/XP, que el calendario respete mi zona horaria local y que no puedan romperse las reglas de modo `study`/`work`,  
**para** confiar en mis datos diarios y tener una base íntegra antes de importar historial CSV (`HU-007`).

- **Implementado:**
  - **Zona horaria local (`DT-02`):** `APP_TIMEZONE` (por defecto `America/Mexico_City`, validado con `ZoneInfo` + `tzdata`) en `app/config.py`, `.env.example` y helper centralizado `app/time_utils.py` (`now_local`, `today_local`, `combine_session_datetime`, `normalize_utc`, `to_local_date`) integrado en `sessions.py`, `analytics.py`, `topics.py`, `subjects.py` y `seed.py`.
  - **Recálculo cronológico seguro (`DT-01`):** nuevo servicio `app/services/recalculation.py` (`recalculate_affected_state` y `replay_topic_state_before`) conectado en `create_session`, `update_session`, `delete_session` y `preview_session`, reconstruyendo de forma determinista el estado DSR del tema, transferencias `applied_topic_ids` y secuencia/tope diario ante ediciones, borrados o sesiones pasadas.
  - **Invariantes de modo y analítica (`DT-03`):** `PUT /api/subjects/{id}` rechaza con `409 Conflict` cambiar `tracking_mode` si el espacio ya tiene sesiones y calcula `applied_sessions_count` real; `analytics.py` contabiliza transferencias solo para temas en modo `study` y aplica el filtro `#tag` en `optimal_review_map`.
  - **Verificación y cierre (`DT-07`, `DT-08`):** 4 nuevas pruebas de integración de regresión en `tests/test_api.py`, `APP_VERSION = "1.1.1"`, `README.md` sincronizado, `alembic check` sin drift y **58/58 pruebas en verde**.

---

## Horizonte `v1.2` — Salud estructural, resiliencia offline y deuda cognitiva *(Publicado en `main` — `v1.2.0`)*

### `[x]` HU-009 · Arquitectura de servicios backend, paginación y linting en CI *(adelantada)*
**Como** desarrollador que está conociendo a fondo una base originalmente vibecodeada,  
**quiero** extraer servicios cohesivos desde los routers grandes (`sessions.py` ~1,097 líneas, `analytics.py` ~626, `topics.py` ~458), eliminar la duplicación con `seed.py`, paginar sesiones y activar validación estática en CI,  
**para** reducir la deuda técnica antes de construir el importador CSV (`HU-007`) y evitar duplicar la lógica por tercera vez.

- **Implementado:**
  - **Servicios backend sin dependencia HTTP (`DT-04`):** extraídos `app/services/exceptions.py`, `app/services/topic_service.py`, `app/services/session_service.py` y `app/services/analytics_service.py`, reduciendo `sessions.py` (133 L), `analytics.py` (39 L) y `topics.py` (79 L) a routers delgados sin imports cruzados entre routers ni de FastAPI en `services/` (asegurado por prueba AST en `tests/test_domain.py`).
  - **Eliminación de duplicación y N+1 (`DT-04`):** `app/seed.py` ahora delega en `session_service.create_session_record` + `recalculate_affected_state` en lote; `topic_service.validate_parent_topic` valida ciclos con una sola consulta SQL; `GET /api/sessions` incorpora paginación opcional `limit`/`offset` retrocompatible.
  - **Calidad estática y pruebas (`DT-07`):** añadidos `pyproject.toml`, `requirements-dev.txt` (`ruff`, `mypy`) y pasos `ruff check app tests alembic` + `mypy app` en `.github/workflows/ci.yml`, además de pruebas para paginación de sesiones, idempotencia/consistencia de `seed.py` y límites de arquitectura (**61/61 pruebas en verde**).
- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`.

---

### `[x]` HU-014 · Modularización del frontend, modo offline real y limpieza de CSS
**Como** usuario diario de Heurix como app local de escritorio (`HU-012`),  
**quiero** dividir el monolito `app.js` (2,406 líneas), eliminar la dependencia de CDNs en runtime y limpiar los parches CSS `!important`,  
**para** poder usar Heurix sin conexión a internet, evitar inconsistencias visuales y preparar una base mantenible antes de añadir nuevas vistas (`HU-007`, `HU-008` y `HU-010`).

- **Implementado:**
  - **Modularización JS e insights en backend (`DT-05`):** dividido `app/static/js/app.js` (2,406 L → 340 L) en módulos ES cohesivos (`state.js`, `dashboard.js`, `sessions-view.js`, `catalog-view.js`, `modals.js`, `app.js`); cálculos de insights movidos al backend (`AnalyticsInsightsSchema` + `_build_insights` en `analytics_service.py`); eliminada `suggestClientWorkBlockType` (ahora sincroniza `work_block_type` desde `POST /api/sessions/preview`); añadido `AbortController` + secuencia en `runSessionPreview`; eliminados `?v=1.1.0` hardcodeados y ramas muertas de tema claro en `charts.js` (ahora lee tokens CSS `:root`).
  - **Soporte offline real y CSS sin `!important` (`DT-06`):** vendored `Chart.js 4.4.7` en `app/static/vendor/chart.umd.min.js`, compilado `app/static/css/tailwind.generated.css` (20 KB) mediante `scripts/build-css.sh` + `tailwind.config.js`, eliminadas todas las dependencias de CDNs en `index.html` (`cdn.tailwindcss.com`, `cdn.jsdelivr.net`, Google Fonts), removidos los 26 `!important` de `styles.css` y corregida la insignia `Trabajo` con `.hx-badge-work`. Verificado con pruebas de integración y sintaxis JS (`63/63` pruebas, `ruff` y `mypy` en verde).

---

### `[x]` HU-008 · Deuda cognitiva e intención de IA en modo Estudio (`v1.2.0`)
**Como** usuario en modo Estudio,  
**quiero** registrar de forma opcional (< 15 s) cómo usé la IA y cómo procesé lo estudiado,  
**para** visualizar deuda cognitiva y posibles brechas entre mi intención y mi procesamiento real sin penalizar mi XP ni mi honestidad.

- **Implementado:**
  - **Dominio y persistencia (`0004_cognitive_debt_dimensions`):** nuevos enums `AiDesignMode`, `ProcessingModality`, `CognitiveDebtRisk` y función pura `evaluate_cognitive_debt` en `app/domain.py` (solo en modo `study`; nunca altera `avatar_xp_earned` ni `mastery_xp_earned`, preservando *Honestidad Protegida*); columnas opcionales con `CheckConstraint` en `StudySession` y migración reversible `0004_cognitive_debt_dimensions`.
  - **Servicios, analítica y exportación:** auto-inferencia de `sin_ia` cuando `ai_delegation_level == 0`, aislamiento estricto respecto a modo `work`, `CognitiveDebtSummarySchema` + `cognitive_debt_highlight` en `analytics_service.py`, columnas CSV (`modo_diseno_ia`, `modalidad_procesamiento`, `deuda_cognitiva_score`) y `data/seed_example.json` enriquecido.
  - **Interfaz modular offline:** chips opcionales de 1 clic en el modal post-sesión (`modals.js`), tarjeta `Deuda cognitiva e intención de IA` con gráfica 100 % apilada por rol de IA (`charts.js`, `dashboard.js`) y sub-etiqueta sutil en el historial (`sessions-view.js`). Verificado con `alembic downgrade`/`upgrade`/`check`, `65/65` pruebas, `ruff` y `mypy` en verde (`v1.2.0`).
- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`.

---

## Horizonte `v2.0` — Gamificación Ética MVP y Rebranding completo *(Publicado en `main` — `v2.0.0`)*

### `[?]` HU-007 · Importación CSV compatible desde `study-tracker` *(Pospuesta — sin CSV histórico por migrar)*
**Como** usuario con historial en el prototipo anterior (`study-tracker`),  
**quiero** importar mis registros CSV con vista previa, validación de errores e idempotencia,  
**para** consolidar mis datos históricos sin duplicados si en el futuro se recuperara un archivo legado.

- **Estado:** Pospuesta el `2026-12-11` al confirmar que no hay CSV histórico por importar; las dependencias estructurales (`HU-013` y `HU-009`) ya quedaron listas por si se reactiva.
- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`.

---

### `[x]` HU-010 · Gamificación ética v2 alineada con Estudio + Trabajo + IA (`v2.0.0` MVP)
**Como** usuario,  
**quiero** una capa de gamificación ética y economía RPG determinista (`v2.0` MVP: 2 divisas visibles sobre billetera SQL extensible a $N$ divisas, temas UI por tokens CSS, títulos, emblemas emoji, logros duales Estudio + Trabajo y *Modo Sobrio*),  
**para** incentivar hábitos sostenibles tanto en estudio como en trabajo sin castigar el uso inteligente de agentes de IA ni fomentar sobretrabajo.

- **Implementado (`v2.0.0` en 4 Fases / PRs):**
  - **Fase 1 — Motor puro, esquema `0005` y catálogo JSON:** `app/gamification.py` (curva continua anti-*farming* `0.4 🪙/min` hasta 4 h + integral logarítmica suave, piso `0`, ramas RPG Estudio/Trabajo, consistencia 14d/28d y evaluador de los 12 logros duales con guarda AST de *Honestidad Protegida*), 7 tablas aditivas en `0005_gamification_mvp` preparadas para `v2.1+` ($N$ divisas, `pity_counter`, `is_shiny`) y `data/gamification_catalog.json` con `code` estable (6 temas UI, 10 emblemas, 19 títulos, 12 logros).
  - **Fase 2 — Servicio ACID, recálculo híbrido y API REST:** `app/services/gamification_service.py` (bootstrap idempotente independiente de `AUTO_SEED` con backfill automático de historial `v1.2.0`, ajuste diario de `🪙` con piso `0`, permanencia e idempotencia de logros/títulos/`💎`), sincronización en `session_service.py`, `weekly_days_goal` desde perfil en `analytics_service.py` y router `app/routers/gamification.py` (`/api/profile`, `/api/achievements`, `/api/shop`, `/api/inventory`, `/api/wallet/ledger`).
  - **Fase 3 — 6 Temas CSS dinámicos y Chart.js:** `tokyo_night`, `nord_frost`, `gruvbox_amber`, `catppuccin_mocha`, `paper_daylight` (claro) y `obsidian_emerald` sin `!important` en `styles.css`, gestor `theme.js` con vista previa reversible y arranque anti-FOUC, y lectura de tokens dinámicos en `charts.js`.
  - **Fase 4 — Pestaña `Perfil`, Header RPG y *Modo Sobrio*:** `app/static/js/gamification.js`, 4.ª pestaña `Perfil` (Ficha RPG dual, ritmo sostenible 14d/28d, logros filtrables, tienda/inventario unificados con vista previa de temas y ledger auditable), identidad + billetera en header y *off-ramp* `Modo Sobrio`.
- **Evolución futura (documentada en Inbox):** curación narrativa de logros/títulos inspirados en personajes e hitos de ciencia y pensamiento (100 % *data-driven* en JSON), *Rested XP* (`v2.0.1`), `study_essence`/`work_essence`, cofres/gacha ético, avatares y *Solo Live-Ops* (`v2.1+`), más la HU independiente del Laboratorio Experimental.
- **Referencia:** `docs/CONTEXTO_FUENTES_GAMIFICACION.md`.

---

### `[x]` HU-011 · Aplicación de rebranding por capas y alineación documental
**Como** creador del producto,  
**quiero** aplicar el nuevo nombre/identidad de forma ordenada por capas y mantener toda la documentación sincronizada con la versión vigente,  
**para** eliminar restos del nombre anterior sin introducir regresiones ni migraciones SQL destructivas innecesarias.

- **Deuda que resuelve:** Cierra por completo `DT-08` (*Baja*).
- **Estrategia aplicada por capas:**
  1. **Capa 1 — Marca visible *(completada en `v1.1.0`)*:** centralizado `APP_NAME = "Heurix"` en `app/config.py`, actualizados `<title>`/header/siglas (`HX`) en `app/static/index.html`, icono oficial `HX`, título de FastAPI y `README.md`.
  2. **Capa 2 — Infraestructura y cliente *(completada en `dev`)*:** migrados `docker-compose.yml`, `.env.example`, `app/config.py` y `.github/workflows/ci.yml` a `heurix` / `heurix_db` / `heurix_pgdata`, y actualizada la clave `localStorage` del cronómetro a `heurix_active_timer_v1` (con respaldo `pg_dump` previo para migrar `stable/`).
  3. **Capa 3 — Código, CSS y documentación viva *(completada en `dev`)*:** renombradas las 19 clases CSS `st-*` → `hx-*` en `app/static/`, limpiados los últimos docstrings/comentarios en `app/models.py` y `app/static/js/timer.js`, actualizado `docs/TUTORIAL_APP_WEB.md` a **Heurix `v1.2.0`**, actualizados `README.md`, `docs/CONTEXTO_FUENTES.md`, `docs/GUIA_DESARROLLO_V2.md` y archivados los documentos `v1.0.0` cerrados en `docs/archivo/`. La tabla interna `study_sessions` / `StudySession` se conserva deliberadamente como nombre técnico interno para evitar migraciones destructivas sin valor funcional.
- **Producción / terceros *(solo si en el futuro se abre a otros usuarios)*:** autenticación, multiusuario, permisos y estrategia automatizada de respaldos.

---

## Horizonte `v2.0.1` — Medición de pausas y energía transversal *(Publicado en `main` — `v2.0.1`)*

### `[x]` HU-015 · Medición de pausas (`Descanso` vs. `Pausa`) en el cronómetro y energía post-sesión transversal *(`v2.0.1`)*
**Como** usuario diario de Heurix que trabaja por bloques completos en el cronómetro,  
**quiero** que el temporizador mida automáticamente cuánto tiempo paso en **descanso intencional** vs. **pausa por interrupción/distracción** y permita registrar mi energía post-sesión también en modo Estudio,  
**para** capturar desde ya datos reales de fricción y recuperación en mi flujo diario sin esfuerzo extra ni tener que acordarme de marcar interrupciones manualmente.

- **Implementado:**
  - **Migración aditiva y dominio (`0006_session_pauses`):** columnas `actual_end_time` (`TIME NULL`), `break_minutes` (`INTEGER NULL`, `CHECK >= 0`) y `paused_minutes` (`INTEGER NULL`, `CHECK >= 0`) en `study_sessions` (preservando `NULL` en sesiones históricas y manuales sin pausas para no fabricar falsos ceros), más helper puro `calculate_focus_efficiency_pct` en `app/domain.py`. `duration_minutes` sigue siendo estrictamente el tiempo neto de foco (`calculate_duration_minutes`, XP, monedas `🪙`, gemas `💎`, DSR y recálculo `HU-013` inalterados).
  - **Cronómetro resiliente a `F5` (`timer.js`, `index.html`, `styles.css`):** botón `Descanso` visible siempre durante sesiones activas (Pomodoro y Libre) midiendo duración real incluso si se acorta o extiende más allá de 5 min (`☕ +MM:SS`); botón `Pausar` midiendo `paused_minutes` en vivo (`⏸ MM:SS`) y auto-sumando `interruptions_count += 1` cuando una pausa continua dura $\ge 30\text{ s}$; botón `Int` conservado para micro-interrupciones sin pausar; persistencia completa en `localStorage` (`heurix_active_timer_v1`).
  - **Energía post-sesión transversal, UI y CSV (`modals.js`, `sessions-view.js`, `session_service.py`):** selector opcional de `post_energy_level` (1–5) habilitado también en modo `Estudio` para calcular $\Delta E$ en ambos modos; inputs editables `Min. descanso` / `Min. pausa` y resumen en modal post-sesión; lectura discreta de pausas, ratio de foco y cierre real en historial; y nuevas columnas CSV (`hora_fin_real`, `min_descanso`, `min_pausa`, `ratio_foco_pct`).
  - **Verificación:** `alembic downgrade 0005_gamification_mvp → upgrade head → alembic check` sin drift, Tailwind recompilado offline (`scripts/build-css.sh`), `78/78` pruebas `pytest` en verde, `ruff check app tests alembic` y `mypy app` limpios.

---

## Horizonte `v2.0.2` — Línea de tiempo intra-sesión y Ciclos Sostenidos *(Publicado en `main` — `v2.0.2`)*

### `[x]` HU-017 · Línea de tiempo intra-sesión, Ciclos Sostenidos (`3:1`) y resumen de sesiones *(`v2.0.2`)*
**Como** usuario diario de Heurix que alterna entre Pomodoro y Cronómetro Libre,  
**quiero** registrar en qué minuto exacto de cada sesión ocurren mis descansos e interrupciones, reconocer los ciclos reales de retorno tras descanso (`Foco → Descanso → Foco`) también en modo Libre y ver un resumen compacto de mis sesiones, ciclos y promedios,  
**para** empezar a capturar datos sobre mis franjas de concentración extrema y reforzar la consistencia de volver tras un descanso planeado.

- **Implementado:**
  - **Migración aditiva `0007_pause_events` y contratos (`models.py`, `schemas.py`):** columna `pause_events` (`JSONB(none_as_null=True) NULL`) con `CheckConstraint` de arreglo JSONB en `study_sessions` (preservando SQL `NULL` en sesiones históricas/manuales y `[]` en cronometradas sin cortes), `PauseEventSchema`, `SessionsSummaryResponse`, `TodayPulseSchema` y `APP_VERSION = "2.0.2"`.
  - **Cronómetro resiliente a `F5` (`timer.js`, `modals.js`, `app.js`):** captura silenciosa de eventos `{"type": "break" | "pause" | "interruption", "at_net_min": int, "duration_sec": int}` persistida con `activeEvent` en `localStorage` (`heurix_active_timer_v1`), enviada en creación y en `/api/sessions/preview` (junto con `actual_end_time`) y preservada al editar notas/metadatos de sesiones existentes.
  - **Motor puro y recálculo determinista (`domain.py`, `recalculation.py`, `session_service.py`):** `calculate_longest_focus_streak` (cortes en `interruption` y `break`/`pause` $\ge 30\text{ s}$), regla proporcional `3:1` (`Foco A >= 20m`, `Foco B >= 20m`, descanso intencional `break` entre `3 min` y `min(15 min, ⌊Foco A / 3⌋)`, nunca `pause`) en modalidad **intra-sesión** y **inter-sesión** mismo día (`actual_end_time` → `start_time`, incluyendo descanso al cierre de sesión), y **equidad de continuidad (`+15 XP` Avatar)** por bloque sin doble conteo `Flow (>= 40m) O Ciclo 3:1` en Estudio y Trabajo (Pomodoro y Libre) con tope diario saludable de `4` bonos/día (`+60 XP` máx.). `duration_minutes` y monedas `🪙` siguen dependiendo estrictamente del tiempo neto de foco (*Honestidad Protegida*).
  - **Visualización compacta y CSV (`index.html`, `dashboard.js`, `sessions-view.js`, `analytics_service.py`, `routers/sessions.py`):** pulso compacto de "Hoy" en 1 sola línea (`today_pulse` global de sesiones, ciclos `3:1`, tiempo neto, tramo máx. y bonos de continuidad), endpoint `GET /api/sessions/summary` + tira resumen filtrable de 5 indicadores en `Sesiones`, insignias discretas `↻ N` / `tramo Xm` en tabla y columnas CSV `tramo_continuo_max_min` y `ciclos_sostenidos`.
  - **Verificación:** `alembic downgrade 0006_session_pauses → upgrade head → alembic check` sin drift, Tailwind recompilado offline (`scripts/build-css.sh`, sin `!important` ni CDNs), sintaxis JS validada con `node --check`, `83/83` pruebas `pytest` en verde, `ruff check app tests alembic` y `mypy app` limpios.

---

## Horizonte `v2.0.3` — Pulido de herramienta diaria *(Publicado en `main` — `v2.0.3`)*

> Incrementos cortos e independientes pensados para eliminar roces reales detectados al usar `stable/` todos los días mientras se acumulan datos para `HU-016` y `v2.1`.

### `[x]` HU-018 · Precisión de clasificación diaria (`Bloque Profundo` por tramo continuo + `time_slot` por punto medio)
**Como** usuario diario de Heurix,  
**quiero** que la sugerencia automática de `Bloque Profundo` reconozca bloques largos con cortes menores (usando `longest_focus_streak` de `HU-017`) y que la franja circadiana (`time_slot`) clasifique por el punto medio de la sesión,  
**para** confiar en los indicadores del Dashboard sin tener que corregir manualmente sesiones largas o sesiones que cruzan fronteras horarias (p. ej. `23:58 → 01:28`).

- **Implementado (cero migración SQL):**
  1. **Bloque Profundo justo (`suggest_work_block_type` en `app/domain.py`):** con `pause_events` (`longest_focus_streak` disponible) sugiere `Profundo` si `longest_focus_streak >= 25 min`, `interruptions_count <= 2` y `paused_minutes / total_minutes < 40%`; sin `pause_events` (manuales), si (`0 int.` y `>= 25 min`) o (`1 int.` y `>= 50 min`); `< 20 min` queda en `Superficial` (`0 int.`) o `Fragmentado` (`>= 1 int.`). `SessionPreviewRequest`, `session_service.py`, `recalculation.py` y `modals.js` sincronizan `break_minutes`/`paused_minutes` y `index.html` renombra el chip a **`Profundo`**.
  2. **Franja circadiana por punto medio (`determine_time_slot` en `app/domain.py`):** calcula el punto medio del intervalo real (`start_time → actual_end_time`, con respaldo `end_time`) soportando cruce de medianoche (`23:58 → 01:28` → `00:43` → `Madrugada`), aplicado en creación, preview y edición sin alterar `session_date` ni los ciclos inter-sesión (`HU-017`).

---

### `[x]` HU-019 · Filtro de periodo en Dashboard (`7 d | 30 d | 90 d | Todo`) y puente *siguiente paso* entre sesiones
**Como** usuario que acumula semanas de estudio y trabajo en proyectos,  
**quiero** filtrar el Dashboard por ventana de tiempo y dejar una nota breve opcional de *"dónde me quedé / siguiente paso"* que reaparezca al retomar ese tema o tarea,  
**para** evaluar mi rendimiento reciente sin que el historial antiguo lo tape y arrancar cada nuevo bloque en menos de 5 segundos.

- **Implementado (cero migración SQL):**
  1. **Selector de periodo en Dashboard (`index.html`, `state.js`, `dashboard.js`, `app.js`):** añadido grupo `7 d | 30 d | 90 d | Todo` en la barra de filtros globales sincronizado con `date_from`/`date_to` locales sobre `GET /api/analytics/summary` y conviviendo con los filtros de modo (`Todo | Estudio | Trabajo`), contexto, espacio, `#tag` y fechas manuales.
  2. **Puente *siguiente paso* reutilizando `study_sessions.notes` (`schemas.py`, `session_service.py`, `routers/sessions.py`, `api.js`, `modals.js`, `index.html`):** campo `sess-notes` visible directamente en 1 línea al cerrar sesiones (Estudio y Trabajo), nuevo endpoint `GET /api/sessions/latest-note` y tarjeta discreta en el modal **Pre-sesión** con la última nota no vacía del tema (o espacio si no hay tema) y fecha relativa (`hoy`, `ayer`, `hace N d`), con degradación limpia cuando no existe ninguna.

---

### `[x]` HU-020 · Aviso discreto offline del cronómetro y respaldo rápido de datos (`stable/`)
**Como** usuario que trabaja en el IDE o en cuaderno con la pestaña de Heurix en segundo plano y acumula datos reales a diario,  
**quiero** un aviso sonoro suave opcional (100 % offline) al completar un bloque o descanso y una forma sencilla de respaldar mi base local sin depender de mi memoria,  
**para** no pasarme de descanso sin darme cuenta y proteger meses de historial frente a cualquier fallo.

- **Implementado (cero migración SQL):**
  1. **Aviso pasivo offline (`timer.js`, `index.html`):** tono suave sintetizado 100 % offline con Web Audio API al completar `25:00` en Pomodoro y `5:00` en `Descanso`, con botón `🔔/🔕` persistido en `localStorage`, degradación segura sin `AudioContext` y soporte opt-in para `Notification API` solo si el usuario lo activa explícitamente.
  2. **Respaldo en 2 capas (`scripts/backup-heurix.sh`, `.gitignore`, `app/services/backup_service.py`, `routers/sessions.py`, `api.js`, `app.js`, `index.html`):** script `scripts/backup-heurix.sh` (`pg_dump` comprimido `.sql.gz` en `backups/` con rotación automática de los últimos 10 y `backups/` en `.gitignore`) + endpoint `GET /api/sessions/export/backup` y botón **"Respaldo JSON"** junto a `Exportar CSV` descargando el snapshot completo (`metadata`, `subjects`, `topics`, `sessions`, `tags`, `profile`, `wallet`, `inventory`, `achievements`). Versión actualizada a `APP_VERSION = "2.0.3"`.

---

## Horizonte `v2.0.4` — Pulido UX, Barra Lateral y separación de vistas *(Publicado en `main` — `v2.0.4`)*

### `[x]` HU-025 · Claridad de microcopy UX, conteo intuitivo de bloques encadenados y exclusión de `#etiqueta`
**Como** usuario diario de Heurix,  
**quiero** que el contador de bloques encadenados refleje los bloques completados en cadena (`0` si es aislado, `2` al completar `Foco → Descanso → Foco`, `3` al añadir un tercero, etc.), que las etiquetas/tooltips usen lenguaje humano (`bloques encadenados`, `ΔE > 0`, *Flow*) y poder **excluir** una `#etiqueta` en los filtros (p. ej. `Estudio` sin `#clase` o `Trabajo` sin `#reunion`),  
**para** entender mis métricas de un vistazo y comparar mi carga total vs. mi autoestudio/trabajo puro sin multiplicar modos ni gráficas.

- **Implementado (cero migración SQL):**
  1. **Conteo intuitivo de bloques encadenados (`0, 2, 3, 4...`) solo intra-sesión (`app/domain.py`):** cuenta cada bloque de foco ($\ge 20\text{ min}$) que quedó enlazado al menos a otro bloque mediante el botón **`Descanso`** (`break` intencional entre `3 min` y $\min(15\text{ min}, \lfloor \text{Foco A} / 3 \rfloor)$) dentro de la misma sesión (si un bloque queda aislado o seguido de descanso sin retorno, vale `0`). Se eliminó el conteo automático por huecos entre sesiones separadas para evitar confundir pausas entre sesiones con descansos intencionales y asegurar que la columna de `Sesiones` sume exacto con el resumen. Las **`Pausas`** (distracción) nunca cuentan ni penalizan XP (*Honestidad Protegida*), y el bono de continuidad (`+15 Avatar XP`, tope `4/día`) sigue disparándose **1 vez por retorno** (`P2`, `P3`...) preservando equidad con *Flow*.
  2. **Renombre y tooltips en lenguaje humano (`index.html`, `dashboard.js`, `sessions-view.js`, `modals.js`, `session_service.py`):** reemplazado `ciclos 3:1` por **`bloques encadenados`** en el pulso de "Hoy", tira resumen de `Sesiones`, tabla, columna CSV (`bloques_encadenados`) y modal post-sesión + tooltip instantáneo explicando la regla `3:1` y *Flow*.
  3. **Aclaración de $\Delta E > 0$ en *Curva de Saturación y Drenaje Diario* (`index.html`):** ampliada la guía `?` explicando qué significa quedar debajo de `0` (drenaje), en `0` (estable) y por encima de `0` (sesiones que activan/energizan).
  4. **Filtro `Incluir / Excluir #etiqueta` (`routers/sessions.py`, `routers/analytics.py`, `session_service.py`, `analytics_service.py`, `state.js`, `dashboard.js`, `app.js`):** añadido `exclude_tag` en `/api/analytics/summary`, `/api/sessions`, `/api/sessions/summary` y `/api/sessions/export/csv`, conectado al toggle **`Con` / `Sin`** junto al selector de `#etiquetas` (sincronizado en Dashboard y Sesiones, 1 etiqueta a la vez).
  5. **Tooltip instantáneo de Heurix y sugerencias base de `#tags` (`styles.css`, `state.js`, `modals.js`):** tooltip flotante sin retardo (`#hx-floating-tooltip` + `data-hx-tip`) en actividades de Estudio (`Pasiva (leer / ver / clase)`), actividades de Trabajo (`Investigación` vs. `Documentación`, etc.), tipos de bloque (`Profundo`, `Fragmentado`, `Superficial`), niveles de IA y procesamiento efectivo; más sugerencias base por modo alineadas con `GUIA_TAXONOMIA_TEMAS_Y_TAGS.md` solo mientras existan menos de 6 etiquetas creadas.
  6. **Gestión visual y fusión ACID de `#Etiquetas` en `Espacios y Temas` (`routers/tags.py`, `schemas.py`, `api.js`, `catalog-view.js`, `modals.js`, `app.js`):** nuevo endpoint `PUT /api/tags/{tag_id}` (renombrar, color y `merge_if_exists=true` sin duplicar asociaciones) + tarjeta `#Etiquetas transversales` con recordatorio `Tema ≠ #tag`, creación rápida, clic para filtrar `Sesiones`, edición/fusión y borrado seguro.
  7. **Verificación:** Tailwind recompilado offline (`scripts/build-css.sh`, sin `!important` ni CDNs), `node --check` en los 11 módulos JS, `alembic check` sin drift, **`98/98`** pruebas `pytest` en verde, `ruff check app tests alembic` y `mypy app` limpios.

---

### `[x]` HU-026 · Barra lateral desplegable con apartados independientes (`Estudios`, `Perfil`, `Tienda`, `Ajustes`) y Temas UI libres
**Como** usuario diario de Heurix,  
**quiero** un menú/barra lateral desplegable que separe por completo mis herramientas de estudio/trabajo de **Perfil**, **Tienda** y **Ajustes**, y que los temas visuales sean una preferencia libre en Ajustes en lugar de una compra de tienda,  
**para** que al entrar a Perfil, Tienda o Ajustes vea únicamente la información de ese apartado (sin mezclar KPIs ni filtros de estudio) y que cambiar la apariencia de mi app no dependa de gastar monedas.

- **Implementado (cero migración SQL · `APP_VERSION = "2.0.4"`):**
  1. **Temas UI 100 % libres en backend (`data/gamification_catalog.json`, `app/services/gamification_service.py`, `app/config.py`):** los 6 `ui_theme` quedan con `unlock_source = "default"`, `price = 0`, `currency_code = null` y `rarity = "comun"`. `_catalog_and_profile_already_synced` y `_ensure_wallets_and_profile` aseguran sincronización e inventario idempotente también en upgrades desde `v2.0.3`, y `equip_cosmetic_item` auto-otorga temas `ui_theme` / `default` faltantes antes de equiparlos.
  2. **Header ultra limpio y barra lateral izquierda overlay (`index.html`, `styles.css`, `app.js`):** cabecera reducida a botón `☰`, marca `HX` (`v2.0.4`), cronómetro siempre visible en las 4 vistas y `+ Registrar` (eliminados nivel/XP, identidad, billetera, consistencia y enlace `API` del header). Barra lateral superpuesta (`#hx-sidebar`, cierra con `Esc`, clic afuera o `×`) con solo 4 enlaces limpios: **`Estudios`**, **`Perfil`**, **`Tienda`** y **`Ajustes`**.
  3. **4 apartados completamente independientes (`index.html`, `gamification.js`, `dashboard.js`, `state.js`, `timer.js`):**
     - **`Estudios`** (`#section-workspace`): KPIs, pulso de Hoy, filtros globales y sus 3 pestañas puras (`Dashboard`, `Sesiones`, `Espacios y Temas`).
     - **`Perfil`** (`#section-profile`): ficha RPG, ramas Estudio/Trabajo, equipado con salto a Tienda, preferencias de nombre/meta semanal, ritmo sostenible (`28d`) y Logros Duales (sin KPIs/filtros ni Tienda).
     - **`Tienda`** (`#section-shop`): balance `🪙`/`💎`, únicamente `Emblemas` y `Títulos` (retirados `Temas UI` y banner de vista previa) y ledger auditable.
     - **`Ajustes`** (`#section-settings`): selector 1-clic de los 6 temas libres, switch de **Modo Sobrio** (que oculta `Perfil` y `Tienda` del menú lateral), controles de avisos del cronómetro (sincronizados vía `heurix:timer-prefs-changed` + `testSound()`), stats locales de BD, `Respaldo JSON`, `Exportar CSV`, enlace `/docs` y **Guía rápida `v2.0.4`**.
  4. **Verificación:** Tailwind recompilado offline (`scripts/build-css.sh`, sin `!important` ni CDNs), `node --check` en los 11 módulos JS, `alembic check` sin drift, **`100/100`** pruebas `pytest` en verde (incluyendo upgrade idempotente de temas y contratos UI de `HU-026`), `ruff check app tests alembic` y `mypy app` limpios, y `http://localhost:8081/api/health` respondiendo `v2.0.4`.

---

## Horizonte `v2.0.5` — Analítica transversal de Foco, Pausas y Energía *(Publicado en `main` — `v2.0.5`)*

### `[x]` HU-016 · Analítica transversal de eficiencia de foco, concentración extrema y saturación energética *(Fase 2)*
**Como** usuario con varias semanas de sesiones registradas con `HU-015` y `HU-017`,  
**quiero** visualizar de forma transversal (`Todo`, `Estudio` y `Trabajo`) cómo afectan mis descansos intencionales vs. interrupciones a mi energía ($\Delta E$), cuál es mi saturación energética diaria combinando toda mi carga del día y en qué minuto del bloque suelo distraerme,  
**para** descubrir mi franja de concentración extrema, mi patrón personal de descanso óptimo y mi desgaste diario real sin duplicar tarjetas por modo.

- **Implementado (cero migración SQL · `APP_VERSION = "2.0.5"`):**
  1. **Fragmentación y Curva de Saturación transversales (`analytics_service.py`, `index.html`, `charts.js`, `dashboard.js`):** ambas operan ahora sobre todas las sesiones filtradas (`Todo`, `Estudio` y `Trabajo`), combinando carga total del día en `Todo` (compatible con `Sin #clase`).
  2. **3 nuevas visualizaciones offline (`domain.py`, `schemas.py`, `analytics_service.py`, `charts.js`, `dashboard.js`, `app.js`):**
     - **Franja de Concentración Extrema:** bandas `0–10m`, `10–20m`, `20–30m`, `30–45m` y `45m+` comparando 1.ª distracción/pausa vs. 1.er descanso planeado + tramo continuo máximo promedio y sesiones limpias.
     - **Descansos vs. Corrido y Cortes:** compara `Encadenados (3:1)`, `Con descanso`, `De corrido` y `Con pausas / cortes` con toggle **`ΔE | Fluidez`**.
     - **Eficiencia Real de Foco:** ratio neto / tiempo total en silla con toggle **`Franja | Espacio`** y tooltip desglosando foco, descanso y pausa promedio.
     - *(Recuperación entre sesiones separadas del mismo día excluida por decisión de alcance).*
  3. **Desbloqueo silencioso a las 15 sesiones cronometradas (`FOCUS_ANALYTICS_MIN_SESSIONS = 15`):** las 3 tarjetas nuevas permanecen ocultas (`hidden`) hasta acumular 15 sesiones globales con telemetría de pausas/eventos (`pause_events`, `break_minutes` o `paused_minutes`), y no vuelven a ocultarse al aplicar filtros de fecha o espacio.
  4. **Ubicación dinámica:** en **`Trabajo`** el bloque de Foco y Energía sube a `order-1`; en **`Todo`** y **`Estudio`** se sitúa en `order-4` debajo de Mapa Circadiano e IA.
  5. **Seed enriquecido (`seed.py`, `data/seed_example.json`):** 26 sesiones recientes con `pause_events`, `break_minutes`, `paused_minutes`, `actual_end_time` y `post_energy_level` transversal para probar todas las gráficas en `dev/`.

---

## Horizonte `v2.1` — Capa Visual Protagonista: El Grafo / Cerebro Heurix *(Evolución progresiva — Capa 1)*

### `[?]` HU-021 · Cerebro Heurix: Grafo interactivo de Conocimiento y Red de Sesiones *(estilo Obsidian + Forest, 100 % offline)*
**Como** usuario que acumula temas, transferencias, etiquetas y ciclos reales en Heurix,  
**quiero** visualizar mi aprendizaje y trabajo como un grafo vivo e interactivo que muestre cómo se conectan mis temas y cómo crece mi red de sesiones cada semana,  
**para** obtener a la vez una herramienta analítica clara y una recompensa visual tangible sin recargar la app con mecánicas pesadas.

- **Por qué es el protagonista de `v2.1`:** Aprovecha conexiones que **ya existen** en PostgreSQL (`parent_topic_id`, `session_applied_topics`, `#tags`, ciclos `3:1`, estado DSR) sin agregar fricción de captura, y unifica utilidad + recompensa visual en una sola metáfora propia de Heurix.
- **Dos vistas sobre el mismo lienzo (evita la "bola de pelo"):**
  1. **Vista "Cerebro" (Conocimiento global):** nodos = Espacios (`subjects`) + Temas/Hitos (`topics`); tamaño = tiempo/maestría; brillo/halo = accesibilidad DSR (Estudio) o actividad reciente (Trabajo); aristas conmutables = jerarquía, Transferencia Aplicada y `#tags`. Clic en nodo abre detalle y botón para iniciar sesión.
  2. **Vista "Red de la Semana / Mes" (magia tipo *Forest*):** cada sesión reciente (7 d / 30 d) enciende una neurona/chispa nueva; los Ciclos Sostenidos (`3:1`) aparecen encadenados y las transferencias lanzan puentes; nunca hay "nodos muertos" (*Honestidad Protegida*).
- **Integración económica ligera:** aprovechando que los temas UI ya pasaron a preferencia libre en `HU-026`, usar `🪙`/`💎` existentes en la vista dedicada de **Tienda** para desbloquear **estilos visuales del Grafo** (*Constelación*, *Red Neuronal*, *Circuito*, *Tinta sobre Papel*). 100 % offline (Canvas 2D / motor local) y versión sobria en `Modo Sobrio`.

---

## Horizonte `v2.2` — Identidad, Avatar y Curación Narrativa *(Evolución progresiva — Capa 2)*

### `[?]` HU-022 · Avatar / Compañero personalizable y curación narrativa de logros, títulos y emblemas
**Como** usuario que ya domina el núcleo de `v2.0` y el Grafo de `v2.1`,  
**quiero** expresar mi identidad con un Avatar/Compañero sobrio personalizable y contar con logros, títulos y emblemas inspirados en personajes e hitos reales de la ciencia y el pensamiento,  
**para** añadir expresión personal sin competir con el flujo diario ni sobrecargar la interfaz inicial.

- **Alcance propuesto:**
  1. **Curación narrativa 100 % *data-driven*:** renombrar logros, títulos y emblemas en `data/gamification_catalog.json` conservando `code` estable (cero migraciones SQL ni pérdida de progreso).
  2. **Avatar sobrio por slots limpios:** activar progresivamente las categorías ya previstas en el esquema `0005` (`hat`, `outfit`, `accessory`, `desk_pet`, `frame`), ocultable en `Modo Sobrio`.

---

## Horizonte `v2.3+` — Coleccionismo profundo y Laboratorio Experimental *(Evolución progresiva — Capa 3)*

### `[?]` HU-023 · Compendio coleccionable y cofres éticos offline
**Como** usuario con un catálogo amplio de piezas de Grafo (`HU-021`) y Avatar (`HU-022`),  
**quiero** un Compendio coleccionable y cofres éticos opcionales 100 % offline (*pity* corto $\le 10$, protección histórica de duplicados y variantes *Shiny*),  
**para** dar sumidero divertido a largo plazo a las recompensas acumuladas sin recurrir a patrones manipulativos.

- **Regla anti-fatiga económica:** mantener únicamente `🪙` y `💎` mientras sea posible; activar divisas de Esencia (`study_essence` / `work_essence`) solo si el tamaño del catálogo realmente las justifica.

---

### `[?]` HU-024 · Laboratorio Experimental personal (`experimental_modules`)
**Como** usuario curioso por optimizar sus propios hábitos de foco y estudio,  
**quiero** activar auto-experimentos personales ligeros (p. ej. *silencio vs. música instrumental*, *bloques 25/5 vs. 45/10*) sobre la columna `experimental_modules` que ya existe en `study_sessions`,  
**para** comparar resultados reales de mis propias hipótesis en el Dashboard.

---

## Matriz de Deuda Técnica integrada al Roadmap *(auditoría 2026-12-11)*

> Cada hallazgo detectado sobre `v1.1.0` (`bedefb6`) quedó asignado por severidad y dependencia dentro del flujo normal de desarrollo (sin quedar aislado en una lista muerta).

| ID | Severidad | Resumen del hallazgo | ¿Lo cubría el backlog previo? | Dónde se corrige | Estado |
|---|---|---|---|---|---|
| **DT-01** | **Alta** | `delete_session` / `update_session` / fechas pasadas no recalculan DSR, `applied_topic_ids` ni secuencia/tope diario. | No (bloqueaba `HU-007`) | **`HU-013`** (`v1.1.1`) | `[x]` |
| **DT-02** | **Alta** | Desfase de zona horaria (`UTC` vs. hora local en semana ISO y $\Delta t$ tras 18:00 en `UTC-6`). | No (bug activo en `stable/`) | **`HU-013`** (`v1.1.1`) | `[x]` |
| **DT-03** | **Media-Alta** | `PUT /api/subjects` permite cambiar `tracking_mode` con sesiones y devuelve `applied_sessions_count=0`; filtros `study`/`#tag` inconsistentes en `analytics.py`. | No | **`HU-013`** (`v1.1.1`) | `[x]` |
| **DT-04** | **Alta** | Routers grandes (`sessions.py` ~1,078 L, `analytics.py` ~648 L, `topics.py` ~451 L), duplicación en `seed.py`, acoplamiento cruzado, N+1 y falta de paginación. | Parcial (`HU-009` solo cubría routers) | **`HU-009`** *(adelantada a inicio de `v1.2`)* | `[x]` |
| **DT-05** | **Media-Alta** | Monolito `app.js` (2,406 L), lógica de dominio e insights duplicados en JS, `?v=1.1.0` hardcodeado y carrera en `runSessionPreview`. | No (`HU-009` era solo backend) | **`HU-014`** (`v1.2`) | `[x]` |
| **DT-06** | **Media** | Dependencia de CDNs en runtime (Tailwind Play, Chart.js, Google Fonts — falla offline) + 26 `!important` en `styles.css` y fuga `bg-sky-50`. | No (bloqueaba uso offline y temas de `HU-010`) | **`HU-014`** (`v1.2`) | `[x]` |
| **DT-07** | **Media** | Sin `ruff` ni `mypy` en CI y huecos de pruebas de regresión (DSR en borrado/edición, `tracking_mode`, timezone, `seed.py`). | Parcial (solo nota en doc de arquitectura) | **`HU-013`** (regresiones ✓) + **`HU-009`** (`ruff`/`mypy`/seed ✓) | `[x]` |
| **DT-08** | **Baja** | `README.md` desfasado respecto a `v1.1.0` y restos menores del nombre anterior (docs, docstrings, CSS `st-*`, `localStorage`, Docker). | Parcial (`HU-011` Capas 2 y 3) | **`HU-013`** (`README.md` ✓) + **`HU-011`** (Capas 2 y 3 ✓) | `[x]` |

---

## Inbox — Ideas sueltas por clasificar

> Anota aquí cualquier molestia, bug, pregunta o idea rápida que surja al usar `stable/` a diario o al leer el código. No hace falta ordenarla al momento; en cada revisión la promovemos a una HU o la descartamos.

- **Rested XP (evaluación post-uso):** Evaluar tras 2–4 semanas de uso real si un bono positivo ligero tras descanso inter-día aporta valor o sobra frente a los Ciclos Sostenidos (`HU-017`) y el Ritmo Sostenible.
- **Peso de clases `Pasiva` en el tope diario de Avatar XP (`250 min`):** Observar tras 2 semanas registrando clases reales con `#clase` si el consumo del tope diario por clases pasivas incomoda al autoestudio vespertino (recordando que `Mastery XP` y `DSR` no tienen tope de 4 h); ajustar solo con evidencia real.
- **Divisas de Esencia (`study_essence` / `work_essence`):** Solo activar si en `v2.3+` el catálogo de coleccionables crece lo suficiente para necesitar sumideros propios por rama; por regla anti-fatiga, priorizar mantener solo `🪙` y `💎`.
- **Rediseño visual y de atractivo de `Tienda e Inventario` *(por afinar con el usuario)*:** Mejorar estética de tarjetas, presentación visual, copy y valor percibido de las recompensas (más allá de emojis simples), evitando huecos visuales en la grilla y evaluando cómo se integra con futuras recompensas (`v2.1+` / `v2.2+`). Dejar sin tocar por ahora hasta juntar el resto de ajustes de diseño.

---

## Registro de decisiones clave

| Fecha | Decisión | Motivo |
|---|---|---|
| 2026-12-10 | Mantener `main` intacto (`:8080`, `AUTO_SEED=false`) y trabajar en `dev` vía `git worktree` (`:8081`, `AUTO_SEED=true`). | Poder usar la versión estable a diario sin riesgo de ensuciar ni romper datos reales. |
| 2026-12-10 | Investigar primero (`HU-002`) antes de agregar columnas de Trabajo o Etiquetas. | Mantener el mismo rigor basado en preguntas y evidencia que en el núcleo de estudio (`CONTEXTO_FUENTES.md`). |
| 2026-12-10 | Separar el tratamiento de IA entre Estudio (deuda cognitiva) y Desarrollo/Trabajo (productividad vs. deuda técnica/de comprensión). | Evitar que la gamificación penalice el uso legítimo y productivo de agentes de IA en proyectos. |
| 2026-12-10 | Explorar un rebranding antes de lanzar, sin renombrar internals prematuramente. | Evitar encasillar el producto en "estudio" sin introducir refactor destructivo en `v1.1`. |
| 2026-12-10 | Aprobar **Heurix (`HX`)** como nombre oficial y terminología adaptativa de UI (`docs/DECISION_REBRANDING.md`). | Abarca estudio + trabajo intelectual con fricción cero bilingüe y proyección comercial limpia; se aplica por capas en `HU-011`. |
| 2026-12-11 | Integrar la auditoría de deuda técnica (`DT-01`–`DT-08`) por severidad: crear `HU-013` (`v1.1.1`), adelantar `HU-009` antes de `HU-007` y crear `HU-014` antes de `HU-008`. | Corregir de inmediato bugs de datos/zona horaria que afectan `stable/`, evitar duplicar por tercera vez la lógica de sesiones en `HU-007` y habilitar soporte offline + frontend modular antes de añadir nuevas vistas. |
| 2026-12-11 | Posponer `HU-007` (importador CSV legado) y cerrar `v1.2.0` con `HU-008` enfocada en deuda cognitiva e intención de IA en modo Estudio. | No existe CSV histórico por migrar desde `study-tracker`; se priorizó entregar valor inmediato en Estudio sin penalizar XP (*Honestidad Protegida*) ni aumentar la fricción de captura (< 15 s). |
| 2026-12-12 | Completar `HU-011` (Capas 2 y 3 seguras) y alinear toda la documentación a Heurix `v1.2.0`, archivando documentos `v1.0.0` en `docs/archivo/`. | Eliminar restos visibles, de infraestructura (`heurix_db`/`heurix_pgdata`), `localStorage` y CSS (`hx-*`) y contradicciones documentales, conservando la tabla SQL `study_sessions` para evitar migraciones destructivas innecesarias. |
| 2026-12-12 | Cerrar diseño del MVP `HU-010` (`v2.0`) en 4 Fases/PRs: 2 divisas visibles (`🪙`/`💎`) sobre BD extensible, pestaña `Perfil` + info en header + *Modo Sobrio*, 6 temas CSS, 12 logros duales, curva continua anti-*farming* (4 h suave) y recálculo híbrido con backfill de `v1.2.0`. | Entregar valor determinista y 100 % ético cuanto antes sin frenarse por arte custom ni curación final de nombres, manteniendo el esquema listo para `v2.1+`. |
| 2026-12-12 | Priorizar `HU-015` (`v2.0.1`: medición de `Descanso` vs. `Pausa` en timer + `post_energy_level` en Estudio) antes de expandir gamificación `v2.1`, difiriendo sus gráficas a `HU-016`. | Corregir fricción real detectada en el flujo diario y empezar a recolectar señal limpia de pausas y $\Delta E$ desde ya, dejando las gráficas para cuando exista muestra suficiente (~20–30 sesiones). |
| 2026-12-14 | Definir `HU-017` (`v2.0.2`: `pause_events` intra-sesión, Ciclos Sostenidos con regla proporcional `3:1`, equidad de Flow en Libre y resumen de sesiones/pulso diario) y ampliar `HU-016` con Franja de Concentración Extrema. | Permitir medir cuándo aparecen distracciones dentro del bloque sin fricción extra y premiar el retorno disciplinado tras descanso (`3 min` a `min(15 min, ⌊Foco A / 3⌋)`) también en modo Libre sin aceptar descansos desproporcionados en bloques cortos. |
| 2026-12-15 | Ordenar la hoja de ruta por evolución progresiva a la par del uso diario: `v2.0.3` (pulido diario `HU-018`–`HU-020`) → `v2.0.4` (`HU-025` + `HU-016`) → `v2.1` (`HU-021` Grafo/Cerebro Heurix) → `v2.2` (`HU-022` Avatar y curación narrativa) → `v2.3+` (`HU-023` Compendio/Cofres y `HU-024` Laboratorio), manteniendo economía simple (`🪙`/`💎`). | Evitar "sopa de mecánicas" desde el día 1, construir en incrementos pequeños guiados por uso real en `stable/` y que cada capa nueva potencie a la anterior sin sobrecargar el flujo diario `< 15 s`. |
| 2026-12-15 | Conservar únicamente **2 modos estructurales (`Estudio` y `Trabajo`)** y resolver contextos específicos (clases, cursos, reuniones) con `#etiquetas` (incluyendo filtro `Excluir #etiqueta` en `HU-025`) y gráficas transversales de foco/energía en `Todo` (`HU-016`). | Evitar la explosión de modos y tarjetas duplicadas, permitiendo ver tanto la carga total del día como el autoestudio o trabajo técnico puro con un solo control ortogonal. |
| 2026-12-17 | Separar la navegación en una **barra lateral desplegable** con apartados independientes (`Estudios`, `Perfil`, `Tienda`, `Ajustes`) y mover los **6 temas UI** a preferencia libre en `Ajustes` (`HU-026`, `v2.0.4`), pasando `HU-016` a `v2.0.5`. | Evitar mezclar métricas de estudio con gamificación/tienda, eliminar la compra artificial de temas básicos de ergonomía y dar una casa ordenada para herramientas, guía rápida y futuras capas (`v2.1+`). |
| 2026-12-20 | Cerrar alcance de `v2.0.4` (`HU-025` + `HU-026`): bloques encadenados (`0, 2, 3...`) únicamente intra-sesión vía botón `Descanso` (sin conteo entre sesiones separadas), filtro `Incluir/Excluir #tag` en Dashboard y Sesiones, tooltip CSS instantáneo + sugerencias base de `#tags`, gestión/fusión de `#tags` en `Espacios y Temas`, header ultra limpio (`☰`, `HX`, cronómetro siempre visible), barra lateral overlay izquierda y `Modo Sobrio` ocultando `Perfil` y `Tienda`. | Alinear el contador de bloques con la intuición real de Pomodoro/Descanso, mantener taxonomía limpia desde las primeras sesiones y aislar por completo el espacio de trabajo del sistema de gamificación. |
