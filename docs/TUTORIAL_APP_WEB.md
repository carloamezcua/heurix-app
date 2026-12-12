# Tutorial completo de uso — Heurix (`v1.2.0`)

Esta guía explica **cómo usar Heurix (`HX`) v1.2.0 de principio a fin**, tanto para **Estudio** (memoria, recuperación activa y deuda cognitiva) como para **Trabajo intelectual / proyectos** (foco profundo, fragmentación y energía $\Delta E$).

---

## 1. ¿Qué es Heurix?

**Heurix** es un **espejo analítico local y 100 % offline** (FastAPI + PostgreSQL 16 en Docker, sin CDNs externos ni cuentas en la nube) diseñado para:

- **Medir sesiones sin fricción (`< 15 s`):** motor dual de tiempo (**Pomodoro → Flow** y **Cronómetro Libre**) persistente ante recargas (`F5`).
- **Separar con rigor Estudio vs. Trabajo:** cada espacio del catálogo tiene su propio modo (`study` o `work`), adaptando vocabulario, campos y gráficas sin mezclar métricas incompatibles.
- **Descubrir patrones reales de tiempo, energía, fragmentación e IA:** visualizaciones basadas en Munzner con franjas de referencia científicas, sin coaching intrusivo ni rachas punitivas (**Honestidad Protegida**).
- **Conservar tus datos localmente:** base relacional PostgreSQL con migraciones versionadas (Alembic) y exportación CSV lista para Excel o análisis externos.

---

## 2. Requisitos e inicio rápido

### Requisitos
- **Docker Engine** y **Docker Compose** (`docker compose`).
- Navegador web moderno (Firefox, Chromium, etc.).

### Arrancar desde terminal (primera vez)

```bash
cd /home/carloamezcua/Proyectos/heurix-app/stable
cp .env.example .env
# Opcional: ajusta AUTO_SEED=false para empezar con base limpia y verifica APP_TIMEZONE=America/Mexico_City
docker compose up -d --build
```

### Abrir la aplicación
- **App web:** `http://localhost:8080`
- **Verificación de salud (API + PostgreSQL):** `http://localhost:8080/api/health`
- **Documentación interactiva de la API (Swagger):** `http://localhost:8080/docs`

### Lanzador de escritorio en Linux (GNOME / Dock)
Si usas Linux, puedes abrir Heurix en un clic desde tu menú de aplicaciones o el Dock (levantando los contenedores bajo demanda solo cuando están apagados):

```bash
./scripts/desktop/install-desktop-launcher.sh
```

- Instala el icono oficial **`HX`** sin necesidad de `sudo`.
- Haz clic derecho sobre el icono en el Dock → **"Detener Heurix (liberar RAM)"** para pausar los contenedores cuando termines.
- Para desinstalarlo: `./scripts/desktop/install-desktop-launcher.sh --uninstall`.

---

## 3. Anatomía de la interfaz

### Barra superior (Header)
- **Marca y versión:** icono **`HX`**, nombre **Heurix** y versión activa (`v1.2.0`).
- **Temporizador Dual:**
  - Selector `Pomodoro` (`25:00` con transición suave a `Flow` sin cortarte la concentración) o `Libre` (cronómetro ascendente).
  - Controles `Iniciar` / `Pausar` / `Reanudar`, contador de interrupciones (`+ Int.`), `Finalizar` y `Descartar`.
  - El título de la pestaña del navegador muestra el reloj en vivo y el estado se guarda en `localStorage` (`heurix_active_timer_v1`).
- **Botón `+ Sesión`:** permite registrar una sesión manual o retroactiva (el backend recalcula automáticamente la cronología DSR, secuencia y tope diario).

### Filtros globales y pestañas
- **Filtro de modo:** `Todo` | `Estudio` | `Trabajo` — adapta KPIs y muestra solo las gráficas pertinentes a cada modo.
- **Filtro de etiqueta (`# Etiqueta`):** filtra el Dashboard completo por cualquier `#tag` transversal (p. ej. `#backend`, `#examen`, `#tesis`).
- **Pestañas principales:**
  1. **Dashboard:** KPIs y gráficas analíticas con guías rápidas (`?`) e insights calculados en el backend.
  2. **Sesiones:** historial filtrable, edición/borrado seguro con recálculo automático y botón **Exportar CSV**.
  3. **Catálogo:** gestión de **Materias / Proyectos** y **Temas / Tareas / Hitos**.

---

## 4. Configurar tu Catálogo (`Estudio` vs. `Trabajo`)

Antes de tu primera sesión (o directamente desde el modal de inicio), crea al menos un espacio en la pestaña **Catálogo**:

### Modo Estudio (`Materia → Tema`)
- **Cuándo usarlo:** asignaturas universitarias, certificaciones, lectura técnica o aprendizaje donde importa la **retención a largo plazo**.
- **Qué habilita:**
  - Contextos: `Escuela`, `Certificación`, `Proyecto Personal`, `Interés Libre`.
  - Jerarquía de temas/subtemas, fecha objetivo de examen y **Fusión ACID de temas** (si creaste dos temas duplicados, puedes fusionarlos sin perder sesiones ni historial DSR).
  - Modelo DSR (Dificultad, Estabilidad y Accesibilidad $R(\Delta t)$), Ventana Óptima de Repaso (`65%–90%`), Doble XP (`Avatar` + `Maestría`), Transferencia Aplicada y **Deuda Cognitiva e Intención de IA**.

### Modo Trabajo (`Proyecto → Tarea / Hito`)
- **Cuándo usarlo:** desarrollo de software, trabajo profesional, investigación operativa o proyectos donde importa el **foco profundo, la fragmentación y la energía**, no memorizar tarjetas.
- **Qué habilita:**
  - Terminología adaptada (`Proyecto` → `Tarea / Hito`), sin exigir métricas de memoria ni fecha de examen.
  - Catálogo fijo de 7 actividades de trabajo (Diseño/Arquitectura, Implementación, Debugging, Revisión/PR, Documentación, Investigación, Coordinación).
  - Bloque automático (`Profundo`, `Fragmentado`, `Superficial`), cambio de energía post-sesión ($\Delta E$), escala de IA basada en **verificación/comprensión humana** (`Nivel 0–3`), pista *ready-to-resume* si marcas `Me atoré` y `mastery_xp = 0` (solo `XP de Avatar` con tope saludable ~4 h/día).

> **Regla de integridad:** una vez que una Materia/Proyecto tiene sesiones registradas, su `tracking_mode` queda bloqueado (`409 Conflict`) para evitar mezclar datos de Estudio y Trabajo.

---

## 5. Flujo diario de sesión (`< 15 s`)

### Paso 1 — Preparación rápida (Pre-sesión)
Al pulsar **Iniciar** en el temporizador:
1. Elige **Materia / Proyecto** y **Tema / Tarea** (puedes crear un tema nuevo en línea con `+ Nuevo tema`).
2. Indica tu **Energía inicial (`1–5`)**.
3. **Micro-chequeo de recuerdo diferido (automático en Estudio):** si el espacio es `Escuela` o `Certificación` y pasó al menos 1 día desde tu última sesión del tema ($\Delta t \ge 1\text{ día}$), Heurix te pregunta en 1 clic cuánto recordabas antes de abrir apuntes. Esto calibra tu memoria real DSR.

### Paso 2 — Ejecutar el bloque
- En **Pomodoro**, al llegar a `25:00` aparece un banner discreto: puedes tomar un **Descanso de 5 min** (no infla tu tiempo neto) o pulsar **Seguir en Flow** para continuar sin romper la concentración.
- Cada vez que algo te interrumpa, pulsa **`+ Int.`** para registrar la fragmentación real.

### Paso 3 — Cierre post-sesión (divulgación progresiva)
Al pulsar **Finalizar** (o `+ Sesión`):
1. Revisa fecha/hora y marca las **Actividades** realizadas.
2. Selecciona tu **Uso de IA (`Nivel 0–3`)**, **Esfuerzo percibido (`1–5`)** y añade `#etiquetas` opcionales con autocompletado.
3. **Campos específicos del modo:**
   - **En Estudio:** soporte (`Cuaderno`, `Obsidian`, `Híbrido`, etc.), temas previos aplicados (*Transferencia Aplicada*, `+40 XP`) y el bloque **opcional** de **Deuda Cognitiva e Intención de IA** (1 clic en *cómo procesaste* —Extracción esforzada, Reconocimiento fluido, Copia pasiva— y, si usaste IA, *rol de la IA* —Tutor/Andamiaje, Co-diseñador, Evaluador socrático, Generación automática—).
   - **En Trabajo:** **Energía al cerrar (`1–5`)** para calcular $\Delta E$ y, si marcas `Me atoré`, un campo corto de pista *ready-to-resume* para retomar rápido al día siguiente.
4. La barra inferior previsualiza en vivo tu **XP de Avatar**, **XP de Maestría** (solo Estudio) y clasificación del bloque antes de guardar.

> **Honestidad Protegida:** reportar olvido, bloqueos, copias pasivas o IA `Nivel 3` **nunca** resta XP de Avatar ni rompe rachas. La app está diseñada para que registrar la verdad siempre sea seguro.

---

## 6. Cómo leer el Dashboard

Cada tarjeta incluye un botón **`?`** con guía de lectura rápida y un resumen inferior calculado en el backend:

### Vistas compartidas (`Todo`, `Estudio` y `Trabajo`)
- **Mapa Circadiano (Energía y Rendimiento por Franja):** descubre en qué horario rindes mejor y dónde cae tu energía.
- **Radiografía de Agencia e IA:** proporción de sesiones por `Nivel 0–3` frente a la referencia del `60%` *Brain-First*.

### Vistas de Estudio (`Todo` o `Estudio`)
- **Calibración Esfuerzo vs. Retención Diferida:** compara esfuerzo percibido contra recuerdo real días después (franja productiva `60%–75%`).
- **Mapa de Ventana Óptima de Repaso (DSR):** posiciona tus temas según accesibilidad estimada $R(\Delta t)$ y destaca la franja `65%–90%` ideal para repasar antes de olvidar.
- **Curva de Maestría y Transferencia:** evolución acumulada de XP consolidada y transferencias entre temas.
- **Deuda Cognitiva e Intención de IA (`v1.2.0`):** barras horizontales apiladas al `100%` por rol de IA mostrando el balance entre *Extracción esforzada*, *Reconocimiento fluido* y *Copia pasiva*, junto con el puntaje promedio de deuda cognitiva y la tasa de brecha intención–procesamiento.

### Vistas de Trabajo (`Todo` o `Trabajo`)
- **Impacto de la Fragmentación:** relaciona interrupciones por sesión con duración de bloque, foco profundo y drenaje de energía.
- **Curva de Saturación y Drenaje Diario:** muestra cómo cambia tu energía ($\Delta E$) y calidad de foco conforme superas las referencias diarias de `4 h` y `6 h`.

---

## 7. Historial, edición segura y exportación CSV

- En **Sesiones** puedes filtrar por materia/proyecto, modo o búsqueda rápida, además de **editar** o **eliminar** cualquier registro.
- Al editar, borrar o insertar una sesión con fecha pasada, Heurix ejecuta un **recálculo cronológico determinista** de los días, secuencia diaria, estado DSR y XP de los temas afectados.
- El botón **Exportar CSV** descarga un archivo UTF-8 con BOM compatible con Excel que incluye contexto, tiempos, actividades, `#etiquetas`, métricas de Trabajo y columnas de Deuda Cognitiva (`modo_diseno_ia`, `modalidad_procesamiento`, `deuda_cognitiva_score`).

---

## 8. Operación diaria y respaldos

Todos tus datos viven en el volumen Docker `heurix_pgdata` dentro de PostgreSQL 16 (`heurix_db`).

```bash
cd /home/carloamezcua/Proyectos/heurix-app/stable

# Detener sin borrar datos (libera RAM)
docker compose stop

# Volver a iniciar
docker compose up -d

# Crear un respaldo SQL completo de tus datos reales
docker compose exec -T db pg_dump -U heurix -d heurix_db > backup_heurix_$(date +%F).sql

# Restaurar un respaldo en caso de necesitarlo
cat backup_heurix_YYYY-MM-DD.sql | docker compose exec -T db psql -U heurix -d heurix_db
```

> **Advertencia:** `docker compose down` conserva tus datos; **`docker compose down -v`** elimina el volumen `heurix_pgdata` y borra la base de datos. Nunca ejecutes `-v` sobre `stable/` sin un respaldo verificado.
