# Backlog e Historias de Usuario — Evolución del Proyecto

**Rama de trabajo:** `dev` (`heurix-app/dev/`)  
**Última actualización:** 2026-12-10  
**Identidad objetivo:** Estudio + Trabajo intelectual/proyectos bajo un mismo techo coherente (foco, trabajo profundo vs. superficial, fragmentación, energía y ritmo circadiano).

> **Convención de estados:**  
> `[ ]` Pendiente · `[~]` En curso · `[x]` Hecho · `[?]` Por investigar/definir

---

## Entornos de trabajo acordados

| Entorno | Rama | Carpeta | Puertos | `AUTO_SEED` | Uso |
|---|---|---|---|---|---|
| **Uso diario (Estable)** | `main` (`v1.1.0`) | `heurix-app/stable/` | `:8080` / `:5432` | `false` | Registro real diario en blanco (Estudio + Trabajo + Etiquetas) |
| **Prueba / Desarrollo** | `dev` | `heurix-app/dev/` | `:8081` / `:5433` | `true` | Experimentación, pruebas de migración, nuevas gráficas y documentación |

---

## Fase 0 — Cimientos, Investigación e Identidad *(Completada)*

### `[x]` HU-001 · Entorno `dev` aislado en paralelo al estable
**Como** usuario y desarrollador del proyecto,  
**quiero** correr una instancia de prueba aislada (`:8081`, volumen propio de PostgreSQL) separada de mi instancia estable de uso diario (`:8080`),  
**para** experimentar y construir nuevas versiones sin riesgo de romper ni mezclar mis datos reales.

- **Criterios de aceptación:**
  - `main` permanece intacto y con `git status` limpio.
  - `dev` vive en `studytracker/dev/` (`git worktree`) sin `container_name` fijos en `docker-compose.yml`.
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
- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`, `docs/PROPUESTA_MODO_TRABAJO_GENERAL.md`.

---

### `[x]` HU-005 · Modo Trabajo por materia/proyecto (`tracking_mode = study | work`)
**Como** usuario que registra trabajo en proyectos (p. ej. desarrollo de software en vacaciones),  
**quiero** marcar una materia/proyecto en modo `Trabajo`,  
**para** capturar sesiones con los indicadores definidos en `HU-002`, sin que me exija métricas de memoria/recall ni me penalice por usar agentes de IA de forma productiva.

- **Implementado:** Migración `0002_work_tracking_mode` (`subjects.tracking_mode`, `study_sessions.work_block_type`, `post_energy_level` y `medium` opcional), catálogo fijo de 7 actividades de trabajo, escala IA `0–3` de verificación humana con Honestidad Protegida (`mastery_xp = 0`, `avatar_xp` con tope ~4 h/día), pista *ready-to-resume* al marcar `Me atoré`, aislamiento de métricas DSR y **Capa 1 del rebranding a Heurix (`HX`)** aplicada en UI, FastAPI y `README.md`. Verificado con `alembic check` y 51/51 pruebas en verde.
- **Dependencias:** `HU-002` (modelo de indicadores y regla de XP/IA) y `HU-004` (Alembic).
- **Referencia previa:** `docs/PROPUESTA_MODO_TRABAJO_GENERAL.md` (Opción C), `docs/CONTEXTO_FUENTES_TRABAJO.md` (§4).

---

### `[x]` HU-006 · Sistema de Etiquetas y analítica de patrones de tiempo/energía
**Como** usuario,  
**quiero** etiquetar mis sesiones y filtrar el dashboard (`Estudio | Trabajo | Todo`),  
**para** descubrir cómo se distribuyen mi tiempo, energía, flujo e interrupciones a través de proyectos y tipos de actividad.

- **Implementado:** Migración `0003_tags` (`tags`, `session_tags`), normalización de slugs (`normalize_tag_slug`), router `/api/tags`, captura rápida de `#tags` con autocompletado y sugerencias frecuentes en modal de sesión, filtro global `Todo | Estudio | Trabajo` + `# Etiqueta`, adaptación sin duplicación de *Mapa Circadiano* y *Radiografía de Agencia e IA*, y las 2 nuevas gráficas de Trabajo (*Impacto de la Fragmentación* y *Curva de Saturación y Drenaje Diario* con referencias en 4h y 6h). Verificado con `alembic check`, ciclo `downgrade/upgrade` y 53/53 pruebas en verde.
- **Dependencias:** `HU-002` y `HU-005`.

---

## Horizonte `v1.2` — Migración selectiva y salud del código

### `[ ]` HU-007 · Importación CSV compatible desde `study-tracker` (18/20/22 columnas)
**Como** usuario con historial en el prototipo anterior (`study-tracker`),  
**quiero** importar mis registros CSV con vista previa, validación de errores e idempotencia,  
**para** consolidar mis datos históricos sin duplicados y poder retirar el repositorio antiguo con seguridad.

- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`.

---

### `[ ]` HU-008 · Rescate selectivo de dimensiones cognitivas y analítica
**Como** usuario,  
**quiero** incorporar solo las dimensiones y gráficas del prototipo anterior que sigan aportando valor real (p. ej. deuda cognitiva, modo de diseño IA en estudio, práctica bloqueada/intercalada, ayudas contextuales),  
**para** conservar lo mejor del prototipo dejando atrás el monolito JS y el almacenamiento local CSV.

- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`.

---

### `[ ]` HU-009 · Limpieza de deuda técnica y legibilidad del backend
**Como** desarrollador que está conociendo a fondo una base originalmente vibecodeada,  
**quiero** dividir los routers grandes (`app/routers/sessions.py` ~839 líneas y `app/routers/analytics.py` ~426 líneas) en servicios pequeños y bien probados,  
**para** reducir la deuda técnica, facilitar la lectura y hacer más seguros los cambios futuros.

- **Referencia:** `docs/DECISION_ARQUITECTURA_Y_MIGRACION.md`.

---

### `[x]` HU-012 · Lanzador de escritorio Linux (`HX` en Dock) con arranque bajo demanda (Opción B)
**Como** usuario diario de Heurix en Linux,  
**quiero** contar con un icono propio (`HX`, tema Tokyo Night) en mi menú de aplicaciones y anclable al Dock que levante `heurix-app/stable/` bajo demanda,  
**para** abrir Heurix en un clic tras reiniciar la computadora sin usar la terminal ni dejar contenedores consumiendo RAM cuando no la uso.

- **Implementado:** Icono oficial `HX` (*Tokyo Night*, PNG con transparencia en `app/static/img/heurix-icon.png`, `heurix-favicon.png` y `heurix-desktop-icon.png`), integración de favicon (`/favicon.ico` + `<link rel="icon">`) y logo en el header de `index.html`, script lanzador bajo demanda (`scripts/desktop/heurix-launcher.sh` con verificación rápida de `/api/health`, candado `flock`, notificaciones `notify-send`, apertura en Firefox y opción `--stop` para liberar RAM) e instalador sin `sudo` (`scripts/desktop/install-desktop-launcher.sh`) con acción de clic derecho *"Detener Heurix (liberar RAM)"* en `~/.local/share/applications/heurix.desktop`.

---

## Horizonte `v2.0` / Futuro — Evaluar después

### `[?]` HU-010 · Gamificación ética v2 alineada con Estudio + Trabajo + IA
**Como** usuario,  
**quiero** reevaluar la propuesta de gamificación de `docs/GUIA_DESARROLLO_V2.md` (cofres, logros, cosméticos),  
**para** asegurar que incentive hábitos sostenibles tanto en estudio como en trabajo sin castigar el uso inteligente de agentes de IA ni fomentar sobretrabajo.

---

### `[?]` HU-011 · Aplicación de rebranding por capas y preparación de lanzamiento
**Como** creador del producto,  
**quiero** aplicar el nuevo nombre/identidad de forma ordenada por capas y evaluar requisitos de producción solo si se abre a terceros,  
**para** actualizar la marca comercial sin introducir regresiones ni migraciones riesgosas innecesarias.

- **Estrategia por capas:**
  1. **Capa 1 — Marca visible *(completada en `dev` junto con `HU-005`)*:** centralizado `APP_NAME = "Heurix"` en `app/config.py`, actualizados `<title>`/header/siglas (`HX`) en `app/static/index.html`, título de FastAPI en `app/main.py` y `README.md`.
  2. **Capa 2 — Infraestructura y repositorio *(planeada, con respaldo previo)*:** renombrar repositorio en GitHub, `COMPOSE_PROJECT_NAME`, `POSTGRES_DB` y volumen Docker si aplica.
  3. **Capa 3 — Nombres internos de código y BD *(opcional / solo si aporta claridad real)*:** evaluar si conviene generalizar `study_sessions` / `StudySession` (`app/models.py`), `StudyMedium` (`app/domain.py`) y prefijos CSS `st-*` mediante migración controlada con Alembic, o conservarlos como nombres internos históricos.
- **Producción / terceros *(solo si se comercializa o abre a otros usuarios)*:** autenticación, multiusuario, permisos y estrategia de respaldos.

---

## Inbox — Ideas sueltas por clasificar

> Anota aquí cualquier molestia, bug, pregunta o idea rápida que surja al usar la app o leer el código. No hace falta ordenarla al momento; en cada revisión la promovemos a una HU o la descartamos.

- *(Aún sin elementos nuevos — listo para capturar ideas conforme uses la app en vacaciones).*

---

## Registro de decisiones clave

| Fecha | Decisión | Motivo |
|---|---|---|
| 2026-12-10 | Mantener `main` intacto (`:8080`, `AUTO_SEED=false`) y trabajar en `dev` vía `git worktree` (`:8081`, `AUTO_SEED=true`). | Poder usar la versión estable a diario sin riesgo de ensuciar ni romper datos reales. |
| 2026-12-10 | Investigar primero (`HU-002`) antes de agregar columnas de Trabajo o Etiquetas. | Mantener el mismo rigor basado en preguntas y evidencia que en el núcleo de estudio (`CONTEXTO_FUENTES.md`). |
| 2026-12-10 | Separar el tratamiento de IA entre Estudio (deuda cognitiva) y Desarrollo/Trabajo (productividad vs. deuda técnica/de comprensión). | Evitar que la gamificación penalice el uso legítimo y productivo de agentes de IA en proyectos. |
| 2026-12-10 | Explorar un rebranding antes de lanzar, sin renombrar internals prematuramente. | Evitar encasillar el producto en "estudio" sin introducir refactor destructivo en `v1.1`. |
| 2026-12-10 | Aprobar **Heurix (`HX`)** como nombre oficial y terminología adaptativa de UI (`docs/DECISION_REBRANDING.md`). | Abarca estudio + trabajo intelectual con fricción cero bilingüe y proyección comercial limpia; se aplica por capas en `HU-011`. |
