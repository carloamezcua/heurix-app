# Tutorial completo de uso — StudyTracker (app web)

Este tutorial explica **cómo usar la aplicación web StudyTracker v1.0.0 de principio a fin**, sin asumir pasos previos. Está basado en el comportamiento actual del repositorio.

> **Nota importante (alcance actual):** StudyTracker está diseñado principalmente para **estudio** (memoria/retención, sesiones de aprendizaje y analítica cognitiva). Aun así, puedes registrar tiempo de proyectos/trabajo personal con el flujo actual (se explica al final).

---

## 1. ¿Qué es StudyTracker?

StudyTracker es una app web local (con Docker) para:

- Registrar sesiones de estudio/trabajo con temporizador.
- Guardar contexto de cada sesión (materia, tema, energía, actividades, soporte, uso de IA, esfuerzo, notas).
- Calcular métricas automáticas (duración, franja horaria, secuencia diaria, capa de progreso, XP).
- Ver un dashboard analítico (KPIs + 5 gráficas) para detectar patrones.
- Gestionar un catálogo de **Materias** y **Temas**.
- Exportar sesiones a CSV.

No hay login ni multiusuario: es para uso personal/local.

---

## 2. Requisitos previos

- **Docker Engine** instalado.
- **Docker Compose** disponible (`docker compose`).
- Navegador web.

Comprobación rápida:

```bash
docker --version
docker compose version
docker ps
```

Si `docker ps` falla con “permission denied”, usa `sudo` o configura el grupo `docker` (ver sección 12).

---

## 3. Instalación e inicio (primera vez)

Desde una terminal:

```bash
cd /home/carloamezcua/Proyectos/studytracker-app
cp .env.example .env
docker compose up -d --build
```

Qué hace esto:
- Crea `.env` con la configuración local.
- Levanta PostgreSQL 16 (`db`) y la app FastAPI (`app`).
- Crea las tablas automáticamente al iniciar.

### Abrir la app

- **App web:** http://localhost:8080
- **Salud (API + DB):** http://localhost:8080/api/health
- **Documentación API (Swagger):** http://localhost:8080/docs

Si todo está bien, `/api/health` responde con estado `ok` y base de datos conectada.

---

## 4. Primer arranque: datos de ejemplo o app en blanco

En `.env` existe:

```env
AUTO_SEED=true
```

- `AUTO_SEED=true`: si la base está vacía, se cargan **datos de ejemplo** automáticamente (idempotente: no se duplican).
- `AUTO_SEED=false`: la app inicia **sin datos de ejemplo**.

### Cómo dejar la app totalmente en blanco (reiniciar datos)

> Esto borra todos tus datos.

1. Edita `.env` y pon:
   ```env
   AUTO_SEED=false
   ```
2. Ejecuta:
   ```bash
   docker compose down -v
   docker compose up -d
   ```

`down -v` elimina el volumen de PostgreSQL (borra la BD). Al volver a levantar con `AUTO_SEED=false`, queda vacía.

### Volver a cargar datos de ejemplo

1. Pon `AUTO_SEED=true` en `.env`.
2. Ejecuta:
   ```bash
   docker compose down -v
   docker compose up -d
   ```

---

## 5. Vista general de la interfaz

La pantalla principal tiene:

### 5.1 Barra superior
- **Logo/Nombre + versión** (`ST StudyTracker v1.0.0`).
- **Nivel de Avatar + XP** (progreso acumulado).
- **Consistencia semanal**: días activos distintos de la semana (meta flexible 4/4 días, sin rachas punitivas).
- **Motor de tiempo** (Pomodoro / Libre) con contador y controles.
- **Botón `+ Registrar`**: para registrar una sesión manual (ya realizada).
- **Enlace `API`**: abre Swagger.

### 5.2 Motor de tiempo (header)
- **Modo**: `Pomodoro` o `Libre`.
- **Contador** (ej. `25:00`).
- **Iniciar / Pausar / Reanudar**.
- **Int (interrupciones)**: cuenta interrupciones **sin cortar** la sesión.
- **Finalizar**: abre el formulario de guardado de sesión con datos prellenados.
- **`×` (descartar)**: descarta el temporizador activo **sin guardar**.
- **Etiqueta de enfoque**: muestra materia/tema cuando se inicia desde “Preparar sesión”.

Cuando un Pomodoro termina aparece un banner:
- **Tomar descanso 5 min**
- **Seguir en Flow** (continúa la sesión como Pomodoro→Flow)

### 5.3 KPIs (5 tarjetas)
- Horas Consolidadas (y % sobre horas brutas)
- Tasa Brain-First (meta ≥ 60%, IA nivel 0–1)
- Retención Diferida (≥ 24h)
- Consistencia Semanal
- Maestría Acumulada (XP de aprendizaje)

### 5.4 Pestañas
- **Dashboard**: gráficas y analítica.
- **Sesiones**: historial, filtros, edición/eliminación y exportación CSV.
- **Materias y Temas**: catálogo (crear/editar/eliminar/fusionar).

### 5.5 Filtros globales (barra superior de contenido)
Aplican a dashboard/sesiones:
- Contexto
- Materia
- Fecha desde / Fecha hasta
- Botón **Limpiar**

---

## 6. Conceptos del modelo (cómo piensa la app)

### 6.1 Jerarquía
**Contexto → Materia/Proyecto → Tema/Hito**

- **Contexto** (fijo): `Escuela`, `Certificación`, `Proyecto Personal`, `Interés Libre`.
- **Materia/Proyecto**: lo que estás estudiando/trabajando (nombre, color, meta semanal).
- **Tema/Hito**: subunidad dentro de una materia (puede tener tema padre).

### 6.2 Regla importante por contexto
- En **Escuela** y **Certificación** el **tema es obligatorio** al registrar sesión.
- En **Proyecto Personal** e **Interés Libre** el tema es opcional.

### 6.3 Qué registra una sesión
Una sesión guarda (entre otros):
- Materia/tema
- Fecha, hora inicio/fin, duración
- Modo de temporizador (`Pomodoro`, `Pomodoro→Flow`, `Cronómetro Libre`)
- Descansos e interrupciones
- Energía (1–5)
- Micro-chequeo de recuerdo (cuando aplica)
- Actividades (1 a 2)
- Soporte (papel+pantalla / solo pantalla)
- Nivel de delegación de IA (0 a 3)
- Esfuerzo percibido
- Temas aplicados (transferencia, opcional)
- Notas

### 6.4 Métricas calculadas automáticamente
La app calcula al guardar: duración, franja horaria, tipo de secuencia diaria, capa de progreso, ventana óptima/recuerdo (cuando aplica) y XP (Avatar y Maestría).

---

## 7. Configuración inicial recomendada (primera vez que la usas)

1. Entra a la pestaña **Materias y Temas**.
2. Crea tus materias/proyectos.
3. Crea temas/hitos dentro de cada materia (o créalos al vuelo al iniciar una sesión).
4. (Opcional) Ajusta filtros de fechas para ver el periodo que te interesa.

### 7.1 Crear una materia
1. Pestaña **Materias y Temas** → **`+ Nueva Materia`**.
2. Completa:
   - **Nombre** (ej. “Cálculo”, “StudyTracker Dev”)
   - **Contexto** (`Escuela`, `Certificación`, `Proyecto Personal`, `Interés Libre`)
   - **Meta semanal (horas)**
   - **Color** (selector o hex)
3. Clic en **Guardar**.

### 7.2 Crear un tema
1. Pestaña **Materias y Temas** → **`+ Nuevo Tema`** (o **`+ Tema`** dentro de una materia).
2. Completa:
   - **Materia**
   - **Nombre**
   - **Tema padre** (opcional, para jerarquía/evolución)
   - **Fecha examen / hito** (opcional)
3. Clic en **Guardar**.

También puedes crear un tema rápido desde el modal de sesión con **`+ Nuevo`**.

---

## 8. Registrar una sesión (flujo completo)

Hay dos formas:

- **A. Con temporizador (recomendado)**: inicia antes de estudiar/trabajar.
- **B. Manual**: registra una sesión ya realizada.

### A) Flujo con temporizador (de inicio a guardado)

#### Paso A1 — Preparar sesión
1. En el header, elige modo **Pomodoro** o **Libre**.
2. Pulsa **Iniciar**.
3. Se abre el modal **“Preparar Sesión de Estudio”**.
4. Selecciona:
   - **Materia / Proyecto**
   - **Tema / Hito** (obligatorio si la materia es Escuela/Certificación)
   - **Energía al iniciar** (1 a 5)
5. Si aplica, responde el **micro-chequeo de evocación (30 s)**:
   - aparece solo para materias de **Escuela/Certificación**
   - y solo cuando el tema tiene una separación de >= 1 día desde el último contacto
   - opciones: **Bien**, **Con esfuerzo**, **Lo olvidé**
6. Pulsa **Iniciar ahora**.

> Alternativa: en ese modal puedes usar **Registrar sin temporizador** para abrir el formulario manual.

#### Paso A2 — Durante la sesión
- **Pausar/Reanudar**: controla el contador.
- **Int**: registra una interrupción (suma al contador, no detiene la sesión).
- **`×`**: descarta el temporizador activo sin guardar.
- Si usas Pomodoro y termina el bloque:
  - **Tomar descanso 5 min** (registra descanso)
  - **Seguir en Flow** (pasa a modo Pomodoro→Flow)

#### Paso A3 — Finalizar y guardar
1. Pulsa **Finalizar**.
2. Se abre **“Registrar Sesión de Estudio”** con datos prellenados (materia/tema/horario/modo/energía/interrupciones/recall).
3. Revisa/completa los campos (ver sección 9).
4. Observa la **vista previa en vivo** de XP y clasificación.
5. Pulsa **Guardar Sesión**.

Al guardar verás un mensaje con XP ganado (Avatar + Maestría).

### B) Flujo manual (sesión ya realizada)

1. Pulsa **`+ Registrar`** (header).
2. Completa todos los campos de la sesión.
3. Guarda.

Este flujo es útil cuando olvidaste iniciar el temporizador.

---

## 9. Completar el formulario de sesión (campo por campo)

### 9.1 Datos básicos
- **Materia / Proyecto**: materia a la que pertenece la sesión.
- **Tema / Hito**: tema específico. Obligatorio en Escuela/Certificación.
- **Fecha**.
- **Inicio** y **Fin** (hora). La duración se calcula automáticamente.
- **Energía (1-5)**.
- **Temporizador (modo)**:
  - `Pomodoro (clásico)`
  - `Pomodoro → Flow`
  - `Cronómetro Libre`
- **Descansos** (número).
- **Interrupciones** (número).
- **Micro-chequeo de recuerdo**: `Sin aplicar` / `Bien` / `Con esfuerzo` / `Lo olvidé`.

### 9.2 Actividades (elige 1 o 2)
- Recuperación
- Generativa
- Ejemplos
- Ejecución
- Pasiva

La app exige **mínimo 1 y máximo 2**.

### 9.3 Soporte
- Papel + pantalla
- Solo pantalla

### 9.4 Delegación de IA (0 a 3)
- **0 — Sin IA**
- **1 — Pistas (Brain-First)**
- **2 — Andamiaje**
- **3 — Delegación**

### 9.5 Esfuerzo percibido
- Fluida
- Retadora
- Pesada
- Me atoré

### 9.6 Campos opcionales
- **Transferencia Aplicada**: enlaza otros temas donde aplicaste lo aprendido (no puede ser el mismo tema principal).
- **Notas de fricción / reflexión**: texto libre.

### 9.7 Vista previa en vivo
Antes de guardar, la app muestra una previsualización (según datos ingresados), por ejemplo:
- duración
- XP de Avatar y Maestría
- capa de progreso
- secuencia diaria
- bloque # del mismo tema en el día
- ventana óptima (sí/no)

Esto ayuda a entender cómo se clasificará la sesión.

### 9.8 Validaciones comunes (si no deja guardar)
- Falta materia.
- Falta tema en una materia de Escuela/Certificación.
- Hora inicio y fin iguales.
- Menos de 1 actividad o más de 2.
- Tema aplicado igual al tema principal.

---

## 10. Dashboard: cómo leerlo

La pestaña **Dashboard** muestra KPIs y gráficas basadas en los filtros activos.

### 10.1 Filtros
Usa contexto/materia/rango de fechas para enfocar el análisis. **Limpiar** reinicia filtros.

### 10.2 Gráficas (con guía integrada)
Cada gráfica tiene un botón **`?`** para mostrar ayuda.

1. **Mapa de Ventana Óptima de Repaso**
   - Muestra temas con accesibilidad estimada `R(Δt, S)`.
   - La franja verde (65%–90%) indica zona productiva de repaso.

2. **Sensación Inmediata vs. Retención Real (Dumbbell)**
   - Compara sensación de fluidez vs retención real >= 24h.
   - Ayuda a detectar “ilusión de competencia”.

3. **Mapa Circadiano: Energía × Franja**
   - Cruza energía inicial con franja horaria.
   - Muestra duración media y % de sesiones que entraron en Flow.

4. **Radiografía de Agencia e IA**
   - Proporción de tiempo por nivel de IA (0–3).
   - Línea de referencia en 60% (Brain-First).
   - Vista por materia o semanal.

5. **Volumen Bruto vs. Consolidado**
   - Horas semanales por capa de progreso:
     - Consolidado/Generativo
     - Construcción/Andamiaje
     - Pasivo/Delegado

6. **Evidencia por Estrategia** (franja inferior)
   - Contrasta retención diferida por secuencia (bloqueado vs entrelazado) y soporte (papel+pantalla vs solo pantalla).
   - Muestra `n` (tamaño de muestra).

---

## 11. Pestaña Sesiones: historial, edición y exportación

### 11.1 Ver y filtrar sesiones
En la pestaña **Sesiones** puedes:
- Buscar por notas/materia/tema.
- Filtrar por nivel de IA.
- Filtrar por soporte.
- Filtrar por capa.
- Ver el conteo total de sesiones mostradas.

También se aplican los filtros globales de contexto/materia/fechas.

### 11.2 Editar una sesión
1. En la tabla, pulsa **Editar**.
2. Modifica los campos.
3. Guarda cambios.

### 11.3 Eliminar una sesión
1. Pulsa **Eliminar**.
2. Confirma la acción.

### 11.4 Exportar CSV
Pulsa **Exportar CSV** para descargar el historial (útil para respaldo o análisis externo).

---

## 12. Pestaña Materias y Temas (catálogo)

### 12.1 Materias
En cada tarjeta de materia verás información como:
- contexto y meta semanal
- número de temas y sesiones
- horas totales/consolidadas
- tasa Brain-First

Acciones:
- **+ Tema** (crear tema en esa materia)
- **Editar**
- **Eliminar** (borra también sus temas y sesiones; se pide confirmación)

### 12.2 Temas
Por tema puedes ver (según datos):
- nombre y jerarquía (tema padre)
- alias fusionados
- revisión/estabilidad y accesibilidad estimada
- XP/maestría y aplicaciones (transferencia)

Acciones:
- **Editar**
- **Fusionar** (si hay otro tema en la misma materia)
- **Eliminar** (las sesiones conservan historial de sesión, pero el tema se elimina)

### 12.3 Fusionar temas (sin perder historial)
Sirve cuando creaste duplicados (ej. “Integrales” e “Integrales básicas”).

1. En un tema, pulsa **Fusionar**.
2. Elige el tema origen a absorber.
3. Confirma.

La fusión conserva historial y agrega alias (según la lógica de la app).

---

## 13. Cómo registrar trabajo/proyectos (con la versión actual)

La app no tiene un modo “Trabajo” dedicado, pero puedes usarla así:

### Opción recomendada (hoy)
- Crea una materia con contexto **`Proyecto Personal`**.
- Nómbrala por proyecto/cliente/colaboración, por ejemplo:
  - `StudyTracker Dev`
  - `Colaboración - Equipo X`
  - `Freelance - Cliente A` (si aplica)
- Usa **temas como tareas** (feature, bug, reunión, documentación).
- Usa **Cronómetro Libre**.
- Escribe notas con formato consistente, por ejemplo:
  - `rama: feat/... | objetivo: ... | resultado: ...`
  - o `cliente: A | tarea: ... | entregable: ... | facturable: sí/no`

### Limitación actual
Los campos y métricas (actividades cognitivas, recall, DSR, XP de maestría) están pensados para estudio, por lo que en trabajo se sentirán “forzados”. Aun así, el registro de tiempo/sesiones y el CSV sí te sirven.

---

## 14. Operación diaria (comandos útiles)

Todos desde la carpeta del proyecto:

```bash
cd /home/carloamezcua/Proyectos/studytracker-app
```

### Levantar / apagar
```bash
docker compose up -d          # iniciar
docker compose down           # apagar (conserva datos)
docker compose down -v        # apagar y BORRAR datos (volumen)
```

### Estado y logs
```bash
docker compose ps
docker compose logs -f app
docker compose logs -f db
```

### Reiniciar
```bash
docker compose restart
```

### Actualizar después de cambios de código
```bash
docker compose up -d --build
```

---

## 15. Solución de problemas (FAQ)

### La app no abre en `localhost:8080`
- Verifica contenedores: `docker compose ps`
- Revisa logs: `docker compose logs -f app`
- Verifica salud: `curl http://localhost:8080/api/health`

### Error “failed to connect to the docker API ... /var/run/docker.sock”
Docker no está corriendo o no está instalado.
- En Fedora (instalado): `sudo systemctl enable --now docker`
- Si falta el servicio: instala Docker Engine.

### “permission denied” con Docker
- Usa `sudo docker ...`, o
- Agrega tu usuario al grupo docker y reinicia sesión:
  ```bash
  sudo usermod -aG docker $USER
  ```
  (aplica al iniciar sesión nueva; `newgrp docker` lo aplica en la terminal actual).

### No me deja guardar una sesión
Revisa:
- Materia seleccionada.
- Tema seleccionado si el contexto es **Escuela** o **Certificación**.
- Inicio y fin no iguales.
- Actividades: mínimo 1, máximo 2.

### No aparece el micro-chequeo de recuerdo
Es normal: solo aparece para **Escuela/Certificación** cuando el tema tiene un último contacto con separación >= 1 día.

### Quiero borrar todo y empezar de cero
Usa la sección 4 (`AUTO_SEED=false` + `docker compose down -v` + `up -d`).

### ¿Dónde se guardan los datos?
En el volumen Docker `studytracker_pgdata` (PostgreSQL). No se borran con `docker compose down`; sí se borran con `docker compose down -v`.

---

## 16. Resumen rápido (chuleta)

1. `docker compose up -d`
2. Abrir http://localhost:8080
3. Crear **Materia** → crear **Temas**
4. Pulsar **Iniciar** (temporizador) o **+ Registrar** (manual)
5. Completar/confirmar datos de la sesión
6. Guardar
7. Revisar **Dashboard** y **Sesiones**
8. Exportar CSV cuando lo necesites
9. Al terminar: `docker compose down` (conserva datos)
