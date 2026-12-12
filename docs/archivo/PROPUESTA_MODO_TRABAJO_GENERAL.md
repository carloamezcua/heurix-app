# Propuesta: soporte de “Trabajo general” (sin romper el modo estudio)

> **Documento histórico (archivado):** Esta propuesta quedó **implementada en `v1.1.0` (`HU-005`, Opción C)** como modo Trabajo nativo (`tracking_mode = study | work`) en **Heurix**. Se conserva aquí solo como registro de diseño; para la operación actual consulta [`README.md`](../../README.md) y [`docs/TUTORIAL_APP_WEB.md`](../TUTORIAL_APP_WEB.md).

**Fecha original:** 2026-12-08  
**Estado:** Implementada (`v1.1.0`, `HU-005`) — archivada  
**Alcance original:** adaptar la base `v1.0.0` para registrar tiempo de trabajo/proyectos además de estudio.

---

## 1. Contexto y problema

StudyTracker v1.0.0 está modelado para **sesiones de estudio** (ciencia cognitiva): DSR/memoria, recall diferido, ventana óptima, capa de progreso, delegación de IA, y Doble XP (Avatar/Maestría). Eso funciona bien para aprender, pero es rígido para medir trabajo general (ej. desarrollo, tareas de proyecto, reuniones técnicas), donde:

- no siempre aplica “recuperación activa”, “recuerdo diferido”, “estabilidad de memoria” o “fecha de examen”;
- el “tema” puede ser en realidad una tarea;
- las métricas útiles son horas, continuidad, distribución por proyecto/tarea y carga, no maestría cognitiva.

El objetivo es **poder registrar tiempo de trabajo ya** (mientras se mejora el producto) y evolucionar el modelo sin perder datos ni el flujo actual de estudio.

---

## 2. Estado actual (referencias en código)

### 2.1 Contextos y reglas de negocio
- `app/domain.py`
  - `SubjectContext` = `Escuela | Certificación | Proyecto Personal | Interés Libre`.
  - `should_prompt_recall_check()` solo para `Escuela` y `Certificación`.
  - DSR/XP: `calculate_retrievability()`, `is_in_optimal_window()`, `update_topic_memory_state()`, `calculate_session_xp()`, `classify_progress_layer()`.
  - `classify_progress_layer()` y XP dependen de actividades + `ai_delegation_level` (semántica de estudio).
- `app/routers/sessions.py`
  - `CONTEXTS_REQUIRING_TOPIC = (Escuela, Certificación)`; obliga `topic_id` en esos contextos.
  - `_compute_derived_metrics()` siempre calcula secuencia, capa de progreso, DSR/ventana óptima y XP para toda sesión.
  - Al crear/editar/eliminar sesión, siempre actualiza estado DSR/maestría del tema (cuando hay `topic_id`).
- `app/routers/topics.py`
  - `compute_topic_live_metrics()` siempre expone retrievability/ventana óptima.
- `app/routers/analytics.py`
  - KPIs/series orientadas a estudio (consolidado, brain-first, retención diferida, mapa de revisión óptima, maestría/XP).

### 2.2 Modelo de datos (PostgreSQL / ORM)
- `app/models.py`
  - `subjects.context` es `String(40)` (no enum de BD) → **agregar un contexto nuevo no requiere migración de esquema**.
  - `topics` contiene campos DSR/maestría (`estimated_stability_days`, `empirical_difficulty`, `review_count`, `mastery_xp`, `mastery_tier`, `target_exam_date`).
  - `study_sessions` requiere/almacena campos de estudio (`energy_level`, `activities` JSONB, `medium`, `ai_delegation_level`, `perceived_effort`, `progress_layer`, `avatar_xp_earned`, `mastery_xp_earned`, recall/DSR). Muchos tienen `NOT NULL`/CHECK.
- `app/schemas.py`
  - Pydantic valida los mismos campos como obligatorios en creación de sesión.
- `app/seed.py`
  - Genera sesiones de estudio y recalcula DSR/XP.

### 2.3 Frontend
- `app/static/js/app.js`
  - `CONTEXT_ORDER` y `CONTEXTS_REQUIRING_TOPIC` hardcodeados.
  - Formulario de sesión siempre pide energía, actividades, medio, delegación IA, esfuerzo, recall (condicional) y muestra XP.
  - Catálogo expone “Meta semanal”, “Estabilidad”, “Próx. repaso óptimo”, “Maestría”.
- `app/static/index.html`
  - Textos/etiquetas orientados a estudio (“Plan de hoy”, “Cerrar sesión”, KPIs de consolidación/brain-first/retención, etc.).
- `app/static/js/charts.js` / analítica: visualizaciones de estudio.

### 2.4 Operación / pruebas
- `docker-compose.yml` + Dockerfile + `app.main` hacen `create_all()` al inicio (no hay Alembic).
- Pruebas: `tests/test_domain.py`, `tests/test_api.py` (README menciona 47 y un nombre de archivo distinto; conviene alinear docs al ejecutar/actualizar tests).

**Implicación clave:** el sistema ya permite registrar algo parecido a trabajo usando `Proyecto Personal` + temas = tareas, pero la semántica y las métricas quedan “forzadas” al modelo de estudio.

---

## 3. Objetivos

1. Registrar tiempo de **trabajo/proyectos** con fricción baja.
2. Mantener **compatibilidad hacia atrás** con datos y flujo de estudio existentes.
3. No mezclar métricas de aprendizaje con métricas de trabajo (evitar “XP/maestría” engañosa en trabajo).
4. Permitir evolución incremental (ramas pequeñas, desplegable en cualquier punto).

## 4. No-objetivos (por ahora)

- Facturación, clientes, tarifas, hojas de tiempo multiusuario o aprobación de horas.
- Sincronización con calendarios/Jira/GitHub.
- Rediseño completo del dominio (se puede planear a futuro).

---

## 5. Opciones de implementación (incrementales)

### Opción A — “Usar como está” (0 cambios de código, inmediato)
**Cómo:** crear una materia `Proyecto Personal` (ej. `StudyTracker Dev` / `Trabajo`) y usar **temas como tareas**. Registrar con cronómetro.

- Pros: inmediato; sin migración; ya queda en historial/CSV/horas.
- Contras: formulario y métricas son de estudio; DSR/XP no significan “trabajo”; ruido cognitivo.
- Recomendado como **puente mientras se desarrolla**.

**Convención sugerida (para no contaminar analítica de estudio):**
- Materia: `Trabajo` o `<Proyecto X>` (contexto `Proyecto Personal`).
- Tema: tarea concreta (`feature-x`, `bugfix-y`, `reunión`, `docs`).
- Actividades/medio/IA: valores neutros consistentes (documentar una convención interna).
- No usar recall/examen en estas materias.

### Opción B — Quick win: agregar contexto `Trabajo` (mínimo código)
Agregar `Trabajo` como `SubjectContext` y tratarlo como `Proyecto Personal` (sin recall obligatorio, tema opcional).

**Cambios esperados:**
- `app/domain.py`: agregar `TRABAJO = "Trabajo"` a `SubjectContext`.
- `app/routers/sessions.py`: mantener `CONTEXTS_REQUIRING_TOPIC` sin `Trabajo` (tema opcional) o parametrizar por conjunto.
- `app/static/js/app.js`: agregar `Trabajo` a `CONTEXT_ORDER` y actualizar filtros/labels.
- `app/static/index.html`: agregar opción en `<select id="subj-context">` y filtro.
- `app/schemas.py`: nada estructural (usa el enum); se adapta al enum.
- `tests/`: agregar caso de creación de materia/sesión con contexto `Trabajo`.

**Impacto BD:** ninguno (columna `context` es string).  
**Riesgo:** bajo.  
**Límite:** sigue calculando DSR/XP de estudio para sesiones de trabajo.

### Opción C — Modo por materia: `tracking_mode = study | work` (recomendada)
Hacer explícito el modo de seguimiento a nivel **materia/proyecto** y bifurcar validación/UI/métricas.

#### C.1 Modelo de datos
Agregar en `subjects`:
- `tracking_mode` (`study` por defecto, `work` para trabajo general). 
  - En BD: `VARCHAR(20)` + CHECK o string validado en app; default `study`.
- (Opcional) `icon` o `kind` solo visual.

**Compatibilidad:** materias existentes => `study`.

**Migración:** requiere migración ligera (Alembic recomendado). Alternativa temporal: script SQL manual; pero el proyecto hoy usa `create_all()` (no altera tablas existentes).

#### C.2 Reglas de dominio/API
- `app/domain.py`:
  - definir `TrackingMode = study|work`.
  - mantener DSR/XP igual para `study`.
  - para `work`, usar una política explícita (ver C.4).
- `app/routers/sessions.py`:
  - derivar reglas por `subject.tracking_mode` (no solo por contexto).
  - `topic_id` requerido solo en `study` para Escuela/Certificación (o configurable).
  - para `work`: no pedir recall; `was_in_optimal_window=False`; `days_since_last_touch` puede seguir calculándose si hay tema (útil) pero sin semántica de examen.
- `app/routers/analytics.py`:
  - separar KPIs/series por modo (o añadir filtro `tracking_mode`).
- `app/schemas.py`:
  - hacer tolerante el payload para `work` (defaults) o usar schemas por modo.

#### C.3 UX (frontend)
- Al crear materia: selector “Modo” (`Estudio` / `Trabajo`).
- Al seleccionar materia en formulario de sesión:
  - **Estudio (actual):** mostrar todo (energía, actividades, medio, IA, esfuerzo, recall, XP).
  - **Trabajo:** mostrar campos mínimos: fecha, inicio/fin (o cronómetro), proyecto, tarea (tema opcional), notas, interrupciones/pausas opcionales. Ocultar DSR/ventana óptima/maestría.
- Dashboard:
  - pestaña o filtro `Estudio | Trabajo | Todo`.
  - Trabajo: horas totales, horas por proyecto, horas por tarea, sesiones, tendencia semanal, distribución por franja, racha de días activos. (Sin “consolidado/brain-first/retención/maestría”).

#### C.4 Política de XP/DSR para trabajo (decisión a tomar)
Opciones:
1. **Neutralizar (recomendada para claridad):** en `work`, `avatar_xp_earned=0`, `mastery_xp_earned=0`, no actualizar DSR del tema.
2. **Solo tiempo (simple):** XP avatar = minutos (o bloques) como “constancia de trabajo”, sin maestría/DSR.
3. **Reusar motor actual:** no tocar cálculos (rápido, pero semánticamente confuso).

Recomendación: **(1)** al inicio; si se quiere gamificación de trabajo, diseñarla aparte (métrica de hábito laboral) para no contaminar maestría de estudio.

#### C.5 Compatibilidad API
- Mantener endpoints existentes.
- Agregar campos opcionales en respuestas (`tracking_mode`).
- Aceptar payloads antiguos (modo estudio por defecto).
- Versionar comportamiento en docs/changelog (no romper clientes actuales).

### Opción D — Generalización de dominio (futuro)
Renombrar conceptualmente a “espacios/proyectos” y “tareas/temas”, con perfiles de campos configurables. Implica refactor amplio (nombres UI, schemas, analítica, docs). Hacer solo después de validar Opción C.

---

## 6. Recomendación (ruta práctica)

1. **Ahora (hoy):** Opción A para empezar a registrar tu tiempo real en ramas de trabajo.
2. **Siguiente PR pequeña:** Opción B (agregar `Trabajo`) + ajustar textos mínimos.
3. **PR estructural:** Opción C con `tracking_mode` en materia, UI condicional y analítica separada.
4. **Luego:** Opción D solo si el producto se orienta a “tracker general”.

Esto permite medir tu tiempo de desarrollo **desde ya** sin esperar el refactor.

---

## 7. Diseño detallado sugerido para Opción C (implementación por archivo)

> Nota: lista de toque estimada; ajustar con pruebas.

### Backend
- `app/domain.py`
  - añadir `TrackingMode` (o equivalente).
  - añadir helper `is_study_mode(...)` / política de campos por modo.
  - (si se neutraliza trabajo) rama en cálculo para retornar XP=0 y no aplicar DSR.
- `app/models.py`
  - `Subject.tracking_mode` (default `study`).
  - (opcional futuro) `StudySession.tracking_mode_snapshot` para auditoría histórica.
- `app/schemas.py`
  - `SubjectCreate/Update/Response`: incluir `tracking_mode`.
  - `SessionCreate/Preview`: aceptar campos de estudio opcionales cuando el modo sea trabajo (o defaults).
- `app/routers/subjects.py`
  - persistir/retornar `tracking_mode`; validarlo.
- `app/routers/sessions.py`
  - seleccionar reglas según modo de la materia.
  - evitar forzar `topic_id`/recall/DSR en trabajo.
  - conservar idempotencia/transaccionalidad actual.
- `app/routers/topics.py`
  - en modo trabajo, ocultar o marcar no aplicables métricas DSR (o dejarlas inactivas).
- `app/routers/analytics.py`
  - filtro `tracking_mode`; separar KPIs de estudio vs trabajo.
- `app/config.py` / `app/main.py`
  - mantener; si se agrega Alembic, ajustar arranque/migraciones.
- `app/seed.py`
  - incluir ejemplos de materia trabajo + sesiones (opcional).

### Frontend
- `app/static/index.html`
  - campo “Modo” en modal de materia.
  - bloque de formulario de sesión con secciones “Estudio” / “Trabajo”.
  - filtros de modo en dashboard/sesiones.
- `app/static/js/app.js`
  - estado `trackingMode`/derivado por materia seleccionada.
  - ocultar/mostrar campos y cambiar validaciones.
  - etiquetas neutrales (“Proyecto/Materia”, “Tarea/Tema”).
- `app/static/js/api.js`
  - enviar/recibir `tracking_mode` y filtros nuevos.
- `app/static/js/charts.js`
  - series de trabajo (horas por proyecto/tarea/semana) o desactivar charts de estudio cuando modo=trabajo.
- `app/static/css/styles.css`
  - ajustes menores de layout/secciones condicionales.

### Datos / migraciones
- Nueva migración Alembic: agregar `subjects.tracking_mode` con default `'study'`.
- Backfill implícito por default.
- **No** usar solo `create_all()` para este cambio en bases existentes.

### Pruebas
- `tests/test_domain.py`: reglas por modo (trabajo no dispara recall/DSR/XP según política elegida).
- `tests/test_api.py`:
  - crear materia `tracking_mode=work`.
  - registrar sesión de trabajo con payload mínimo.
  - asegurar que sesión de estudio sigue comportándose igual.
  - filtros/analytics por modo.
- Actualizar README/guía de desarrollo con el nuevo flujo.

---

## 8. Plan de migración y compatibilidad

- **DB existente:** agregar columna con default `study`; no tocar filas previas.
- **API:** campos nuevos opcionales; defaults seguros.
- **UI:** progressive disclosure por modo.
- **Sesiones históricas:** se consideran estudio (comportamiento actual).
- **Rollback:** seguro si solo se agregó columna y lógica es backward-compatible; evitar borrado/destrucción de columnas.

---

## 9. Riesgos y mitigaciones

- **Contaminar métricas de estudio con sesiones de trabajo.**  
  *Mitigación:* `tracking_mode` explícito + filtros separados + política de XP/DSR neutra para trabajo.
- **Romper formulario actual por campos obligatorios.**  
  *Mitigación:* validación condicional en backend y UI por modo.
- **Drift de esquema (sin Alembic).**  
  *Mitigación:* introducir Alembic en la PR de cambio de modelo.
- **Desalineación docs/tests.**  
  *Mitigación:* actualizar README/guías y ejecutar `pytest` en contenedor.
- **Naming confuso (“Materia/Tema”).**  
  *Mitigación:* etiquetas adaptativas en UI (modo trabajo: Proyecto/Tarea).

---

## 10. Flujo recomendado para trabajar “desde ya” (ramas + registro de tiempo)

Mientras se implementa C:

1. Crear rama por mejora: `feat/work-mode-context`, `feat/work-tracking-mode`, etc.
2. Crear materia `Proyecto Personal` llamada `StudyTracker Dev` (Opción A).
3. Crear temas por tarea/rama (`modo-trabajo-ui`, `tracking-mode-db`, `analytics-work`).
4. Registrar cada bloque de trabajo como sesión (cronómetro) y usar `notes` para enlazar rama/PR/commit.
5. Al final del día/semana: revisar horas en dashboard + exportar CSV.

**Convención de notas (sugerida):** `rama:<nombre> | objetivo:<...> | resultado:<...>`

---

## 11. Criterios de aceptación (para la futura implementación)

- Puedo crear una materia de modo `Trabajo` y registrar una sesión en <15 s.
- No se me exige recall/ventana óptima/maestría para trabajo.
- Las sesiones de trabajo no distorsionan KPIs de estudio (o se filtran claramente).
- Las sesiones de estudio existentes siguen funcionando igual.
- La suite `pytest` pasa y la migración aplica sobre una BD existente.
