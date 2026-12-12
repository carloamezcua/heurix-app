# Tutorial completo de uso — Heurix (`v2.0.0`)

Esta guía explica **cómo usar Heurix (`HX`) v2.0.0 de principio a fin**, tanto para **Estudio** (memoria DSR, recuperación activa y deuda cognitiva) como para **Trabajo intelectual / proyectos** (foco profundo, fragmentación y energía $\Delta E$), incluyendo la capa de **Gamificación Ética, Perfil RPG y 6 Temas dinámicos** incorporada en `v2.0.0`.

---

## 1. ¿Qué es Heurix?

**Heurix** es un **espejo analítico local y 100 % offline** (FastAPI + PostgreSQL 16 en Docker, sin CDNs externos ni cuentas en la nube) diseñado para:

- **Medir sesiones sin fricción (`< 15 s`):** motor dual de tiempo (**Pomodoro → Flow** y **Cronómetro Libre**) persistente ante recargas (`F5`).
- **Separar con rigor Estudio vs. Trabajo:** cada espacio del catálogo tiene su propio modo (`study` o `work`), adaptando vocabulario, campos y gráficas sin mezclar métricas incompatibles.
- **Descubrir patrones reales de tiempo, energía, fragmentación e IA:** visualizaciones basadas en Munzner con franjas de referencia científicas, sin coaching intrusivo ni rachas punitivas (**Honestidad Protegida**).
- **Sostener el hábito con gamificación ética (`v2.0.0`):** progresión RPG dual (Estudio + Trabajo), economía determinista anti-*farming* (`🪙`/`💎`), 12 logros duales, 6 temas visuales offline y **Modo Sobrio** para ocultar el cromo RPG cuando prefieras enfoque puro.
- **Conservar tus datos localmente:** base relacional PostgreSQL con migraciones versionadas (Alembic `0001`–`0005`) y exportación CSV lista para Excel o análisis externos.

---

## 2. Requisitos e inicio rápido

### Requisitos
- **Docker Engine** y **Docker Compose** (`docker compose`).
- Navegador web moderno (Firefox, Chromium, etc.).

### Arrancar desde terminal (primera vez o al actualizar)

```bash
cd /home/carloamezcua/Proyectos/heurix-app/stable
cp .env.example .env   # Solo la primera vez
# Verifica AUTO_SEED=false para uso diario limpio y APP_TIMEZONE=America/Mexico_City
docker compose up -d --build
```

> **Si actualizas desde `v1.2.0`:** las migraciones de Alembic (`0005_gamification_mvp`) se aplican automáticamente de forma aditiva al arrancar y realizan un **backfill automático** sobre tus sesiones previas para calcular tus niveles RPG, monedas, semanas meta y logros ya cumplidos sin perder ningún dato.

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
- **Marca y versión:** icono **`HX`**, nombre **Heurix** y píldora con la versión activa (`v2.0.0`).
- **Identidad RPG y billetera (`v2.0.0`):**
  - Nivel de Avatar (`Nv. X`) con barra de progreso polinomial, **emblema + título equipados** y saldo rápido de monedas y gemas (`🪙 · 💎`). Al hacer clic abren directamente la pestaña **Perfil**.
  - Si activas el **Modo Sobrio**, el emblema/título y la billetera se ocultan discretamente sin dejar de acumular progreso.
- **Consistencia semanal flexible:** muestra los días activos distintos de la semana ISO frente a tu meta configurable (`Semana X/4 d` por defecto, ajustable de `1` a `7` días/semana en **Perfil**).
- **Temporizador Dual:**
  - Selector `Pomodoro` (`25:00` con transición suave a `Flow` sin cortarte la concentración) o `Libre` (cronómetro ascendente).
  - Controles `Iniciar` / `Pausar` / `Reanudar`, contador de interrupciones (`Int 0`), `Finalizar` y descartar (`×`).
  - El título de la pestaña del navegador muestra el reloj en vivo y el estado se guarda en `localStorage` (`heurix_active_timer_v1`).
- **Botón `+ Registrar`:** permite capturar una sesión manual o retroactiva (el backend recalcula automáticamente la cronología DSR, secuencia, tope diario y economía RPG).

### Filtros globales y pestañas
- **Filtro de modo:** `Todo` | `Estudio` | `Trabajo` — adapta KPIs y muestra solo las gráficas pertinentes a cada modo.
- **Filtro de etiqueta (`# Etiqueta`):** filtra el Dashboard completo por cualquier `#tag` transversal (p. ej. `#backend`, `#examen`, `#tesis`).
- **Pestañas principales (4 vistas):**
  1. **Dashboard:** 5 KPIs compactos y gráficas analíticas con guías rápidas (`?`) e insights calculados en el backend.
  2. **Sesiones:** historial filtrable, edición/borrado seguro con recálculo automático y botón **Exportar CSV**.
  3. **Catálogo:** gestión de **Materias / Proyectos** y **Temas / Tareas / Hitos**.
  4. **Perfil (`v2.0.0`):** Ficha RPG dual, Ritmo Sostenible (14d/28d), Logros Duales, Tienda e Inventario (temas, emblemas y títulos) y ledger auditable.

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
- Cada vez que algo te interrumpa, pulsa **`Int`** para registrar la fragmentación real sin cortar la sesión.

### Paso 3 — Cierre post-sesión (divulgación progresiva)
Al pulsar **Finalizar** (o `+ Registrar`):
1. Revisa fecha/hora y marca las **Actividades** realizadas.
2. Selecciona tu **Uso de IA (`Nv. 0` a `Nv. 3`)**, **Esfuerzo percibido** (`Fluida`, `Retadora`, `Pesada`, `Me atoré`) y añade `#etiquetas` opcionales con autocompletado.
3. **Campos específicos del modo:**
   - **En Estudio:** soporte (`Papel + pantalla` o `Solo pantalla`), temas previos aplicados (*Transferencia Aplicada*, `+40 XP`) y el bloque **opcional** de **Deuda Cognitiva e Intención de IA** (1 clic en *cómo procesaste* —Extracción esforzada, Reconocimiento fluido, Copia pasiva— y, si usaste IA, *rol de la IA* —Tutor/Andamiaje, Co-diseñador, Socrático, Generación auto.—).
   - **En Trabajo:** **Energía al cerrar (`1–5`)** para calcular $\Delta E$ y, si marcas `Me atoré`, un campo corto de pista *ready-to-resume* para retomar rápido al día siguiente.
4. La barra inferior previsualiza en vivo tu **XP de Avatar**, **XP de Maestría** (solo Estudio) y clasificación del bloque antes de guardar. Al confirmar, un aviso discreto muestra el progreso acreditado (XP, monedas `🪙` y logros/gemas `💎` si desbloqueaste alguno).

> **Honestidad Protegida:** reportar olvido, bloqueos, copias pasivas o IA `Nivel 3` **nunca** resta XP de Avatar, monedas ni logros, y tampoco rompe rachas. Registrar la verdad siempre es seguro.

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
- **Deuda Cognitiva e Intención de IA:** barras horizontales apiladas al `100%` por rol de IA mostrando el balance entre *Extracción esforzada*, *Reconocimiento fluido* y *Copia pasiva*, junto con el puntaje promedio de deuda cognitiva y la tasa de brecha intención–procesamiento.

### Vistas de Trabajo (`Todo` o `Trabajo`)
- **Impacto de la Fragmentación:** relaciona interrupciones por sesión con duración de bloque, foco profundo y drenaje de energía.
- **Curva de Saturación y Drenaje Diario:** muestra cómo cambia tu energía ($\Delta E$) y calidad de foco conforme superas las referencias diarias de `4 h` y `6 h`.

---

## 7. Pestaña Perfil: Gamificación Ética, Temas y Modo Sobrio (`v2.0.0`)

La cuarta pestaña (**Perfil**) concentra toda la capa motivacional de `v2.0.0`, diseñada 100 % determinista (sin azar manipulativo ni castigos por descansar):

### Ficha RPG y Progresión Dual
- Muestra tu **Nivel Global** (curva polinomial $100 \cdot L^{1.45}$) junto con dos ramas independientes: **Estudio** y **Trabajo**.
- Permite editar tu **Nombre visible**, ajustar tu **Meta semanal** (`1` a `7 días / sem`, reflejada en el header y el Dashboard) y activar o desactivar el **Modo Sobrio (Enfoque Puro)**.

### Economía Ética (`🪙` Monedas y `💎` Gemas)
- **Monedas (`🪙`):** se ganan por tiempo neto registrado con una **curva continua anti-*farming***: `0.4 🪙/min` (`10 🪙` cada 25 min, `96 🪙` al llegar a `4 h/día`) y amortiguamiento logarítmico suave a partir de las 4 h para no fomentar sobretrabajo ni premiar dividir bloques artificialmente. Si editas o borras sesiones, el ajuste diario es exacto y nunca deja saldo negativo (piso `0`).
- **Gemas (`💎`):** recompensan hitos significativos y son **permanentes** (nunca se descuentan): `+10 💎` cada 5 niveles globales, `+5 💎` por cada semana en la que cumples tu meta de días activos, y premios por desbloquear logros.

### Ritmo Sostenible (sin rachas punitivas)
- Sustituye las rachas frágiles por indicadores de constancia saludable: días activos de **esta semana**, ventana móvil de los **últimos 14 días**, total de **semanas meta** cumplidas y un **mapa de calor de 28 días**.

### Logros Duales y Hitos Raros
- **12 logros permanentes** filtrables por `Todos`, `Estudio`, `Trabajo` y `Hitos Raros`. Cada logro desbloqueado otorga `💎` y, en hitos especiales, títulos exclusivos.

### Tienda, Inventario, 6 Temas UI y Ledger Auditable
- Catálogo unificado con **35 elementos desbloqueables** (con filtro `Solo míos`):
  - **6 Temas UI dinámicos (100 % offline):** *Tokyo Night* (base), *Nord Frost*, *Gruvbox Ámbar*, *Catppuccin Mocha*, *Papel Editorial* (modo claro) y *Obsidiana Esmeralda*.
  - **Vista previa reversible:** puedes pulsar **Probar** en cualquier tema de la tienda antes de comprarlo (incluso las gráficas de Chart.js se adaptan al instante) y restaurar tu tema activo con un clic desde el banner superior.
  - **10 Emblemas** y **19 Títulos** equipables que aparecen en tu Ficha RPG y en el header.
- **Ledger auditable:** al pie de la tienda puedes desplegar el **historial transparente de los últimos 30 movimientos** de monedas y gemas con concepto, referencia, cambio y saldo resultante.

---

## 8. Historial, edición segura y exportación CSV

- En **Sesiones** puedes filtrar por materia/proyecto, modo o búsqueda rápida, además de **editar** o **eliminar** cualquier registro.
- Al editar, borrar o insertar una sesión con fecha pasada, Heurix ejecuta un **recálculo cronológico determinista** de los días, secuencia diaria, estado DSR, XP de los temas afectados y saldo diario de monedas (`🪙`), preservando siempre los logros y gemas (`💎`) ya obtenidos.
- El botón **Exportar CSV** descarga un archivo UTF-8 con BOM compatible con Excel que incluye contexto, tiempos, actividades, `#etiquetas`, métricas de Trabajo y columnas de Deuda Cognitiva (`modo_diseno_ia`, `modalidad_procesamiento`, `deuda_cognitiva_score`).

---

## 9. Operación diaria y respaldos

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
