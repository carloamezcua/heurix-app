# Guía de Expansión Paso a Paso — Heurix (Fase II: Gamificación Ética y Laboratorio v2.0.0)

> **Propósito de este documento:** Propuesta técnica original para construir la **Fase II (`v2.0.0`)** de **Heurix** sobre la base inicial de `v1.0.0` (archivada en [`docs/archivo/GUIA_DESARROLLO.md`](archivo/GUIA_DESARROLLO.md)), sin romper contratos previos ni requerir migraciones destructivas en PostgreSQL.
>
> **Nota de vigencia (`v2.0.0`):** Este documento se conserva como **referencia histórica del borrador inicial**. El diseño definitivo implementado en **`v2.0.0` (`main`)** para Estudio + Trabajo + IA + Deuda Cognitiva + Gamificación Ética está documentado en [`docs/CONTEXTO_FUENTES_GAMIFICACION.md`](CONTEXTO_FUENTES_GAMIFICACION.md) y en [`docs/TUTORIAL_APP_WEB.md`](TUTORIAL_APP_WEB.md).
>
> **Prerrequisito obligatorio:** Haber completado y etiquetado **`v1.0.0`** (núcleo relacional de 3 niveles, motor dual `Pomodoro → Flow`, motor de Doble XP en `app/domain.py`, columna `study_sessions.experimental_modules` y las 5 visualizaciones principales).

---

## Tabla de Contenidos

1. [Qué Agrega la Fase II (`v2.0.0`) y Principios de Diseño](#1-qué-agrega-la-fase-ii-v200-y-principios-de-diseño)
2. [Arquitectura Aditiva (Cero Ruptura con `v1.0.0`)](#2-arquitectura-aditiva-cero-ruptura-con-v100)
3. [Extensión del Modelo de Datos Relacional (PostgreSQL 16)](#3-extensión-del-modelo-de-datos-relacional-postgresql-16)
4. [Especificación Matemática de Gamificación (`app/gamification.py`)](#4-especificación-matemática-de-gamificación-appgamificationpy)
5. [Reglas de Higiene Estadística del Laboratorio Experimental](#5-reglas-de-higiene-estadística-del-laboratorio-experimental)
6. [Contratos REST Adicionales (`/api/profile`, `/api/chests`, `/api/shop`, `/api/lab`)](#6-contratos-rest-adicionales-apiprofile-apichests-apishop-apilab)
7. [Mapa de Versionado SemVer (`v1.1.0` → `v2.0.0`)](#7-mapa-de-versionado-semver-v110--v200)
8. [Plan de Implementación Paso a Paso (Fases V2-1 a V2-5)](#8-plan-de-implementación-paso-a-paso-fases-v2-1-a-v2-5)
   - [Fase V2-1: Motor Puro de Cofres Gacha, Pity, Shiny y Logros](#fase-v2-1-motor-puro-de-cofres-gacha-pity-shiny-y-logros)
   - [Fase V2-2: Persistencia y API de Perfil, Cofres, Inventario, Tienda y Logros](#fase-v2-2-persistencia-y-api-de-perfil-cofres-inventario-tienda-y-logros)
   - [Fase V2-3: Interfaz de Avatar, Apertura de Cofres, Cosméticos de UI y Logros](#fase-v2-3-interfaz-de-avatar-apertura-de-cofres-cosméticos-de-ui-y-logros)
   - [Fase V2-4: Pestaña de Laboratorio Experimental y Grafo de Transferencias](#fase-v2-4-pestaña-de-laboratorio-experimental-y-grafo-de-transferencias)
   - [Fase V2-5: Verificación Integral, Pruebas E2E y Liberación `v2.0.0`](#fase-v2-5-verificación-integral-pruebas-e2e-y-liberación-v200)

---

## 1. Qué Agrega la Fase II (`v2.0.0`) y Principios de Diseño

En `v1.0.0` ya quedó funcionando la matemática de **Doble Progresión** (`avatar_xp_earned`, `mastery_xp_earned`, curva polinomial $100 \times L^{1.45}$, factor anti-*cramming* $D_{\text{cram}}(k)$ e insignias vivas `Bronce` → `Cristal`). En `v2.0.0` se activan las dos grandes capas de largo plazo del Blueprint:

1. **Capa de Gamificación Ética (*Octalysis White Hat* + *SDT*):**
   - **Perfil y Avatar personalizable:** Ropa, accesorios, acompañantes de escritorio, marcos de perfil y cosméticos funcionales de interfaz (temas de color, paletas de gráficos, sonidos ambientales para Pomodoro).
   - **Sistema de Cofres (*Gacha*) con *Shiny* y *Pity System*:** Recompensas sorpresa vinculadas exclusivamente a hechos objetivos (completar bloques, `Pomodoro → Flow`, micro-chequeo previo, Ventana Óptima, entrelazado) con **Candado Anti-Trampa** absoluto.
   - **Catálogo de Logros y Títulos de Ciencia del Aprendizaje:** Insignias por hitos significativos (*Arquitecto de Esquemas*, *Puente Conceptual*, *Mente en Papel*, *Rescatista del Olvido*, *Fracaso Productivo*).
2. **Pestaña de Laboratorio y Exploración Longitudinal:**
   - **Módulos Experimentales activables por temporadas (2–3 semanas):** Permite activar variables temporales (ej. *horas de sueño*, *lugar de estudio*, *predicción JOL*) guardándolas en `study_sessions.experimental_modules` (`JSONB`) con **regla estadística estricta ($n \ge 15$ sesiones)** antes de habilitar cruces analíticos.
   - **Visualización 6 (*Small Multiples* de Secuencia y Soporte):** Comparación lado a lado de retención diferida entre `Bloqueado / Entrelazado Relacionado / Entre Materias` y `Papel + pantalla / Solo pantalla`, mostrando siempre el tamaño de muestra $n$.
   - **Visualización 7 (Grafo de Evolución y Transferencia de Temas):** Nodos de temas conectados por `Viene de...` (`parent_topic_id`) y `Aplicado en...` (`session_applied_topics`).

### Reglas éticas innegociables (heredadas de `docs/CONTEXTO_FUENTES.md`)
- **Candado Anti-Trampa en Cofres:** Ni la obtención del cofre ni las probabilidades de rareza/*Shiny* pueden reducirse por marcar `ai_delegation_level = 3`, `perceived_effort = me_atore` o `delayed_recall_check = forgot`.
- **Cero mecánicas *Black Hat*:** Sin rachas diarias punitivas, sin cofres que expiren por inactividad, sin pérdida de cosméticos ni moneda real.
- **Integridad estadística:** Ningún gráfico experimental se muestra con menos de `15` observaciones válidas.

---

## 2. Arquitectura Aditiva (Cero Ruptura con `v1.0.0`)

Todos los módulos nuevos se añaden como capas aditivas que escuchan o complementan los endpoints existentes de `v1.0.0`:

```text
app/
├── gamification.py              # [NUEVO] Lógica pura: cofres, rarezas, Shiny, Pity y evaluador de logros
├── routers/
│   ├── gamification.py          # [NUEVO] /api/profile, /api/chests, /api/inventory, /api/shop, /api/achievements
│   └── lab.py                   # [NUEVO] /api/lab/modules, /api/lab/analytics, /api/lab/topic-graph
└── static/js/
    ├── gamification.js          # [NUEVO] Apertura animada de cofres, inventario, tienda y logros
    ├── avatar.js                # [NUEVO] Renderizador modular SVG/capas del avatar y temas de UI
    └── lab.js                   # [NUEVO] Pestaña Laboratorio: módulos experimentales, Small Multiples y Grafo
tests/
├── test_gamification.py         # [NUEVO] Pruebas deterministas (RNG inyectable) de cofres, Pity, Shiny y logros
└── test_lab.py                  # [NUEVO] Pruebas de módulos experimentales, regla n >= 15 y grafo de temas
```

**Por qué separar `app/gamification.py` de `app/domain.py`:** `domain.py` contiene la ciencia cognitiva determinista (DSR, secuencias, capas, Doble XP). `gamification.py` encapsula el componente probabilístico (RNG inyectable para *gacha*/*Shiny*), las reglas de *pity* y los disparadores de logros, manteniendo ambos archivos pequeños, legibles y fáciles de probar.

---

## 3. Extensión del Modelo de Datos Relacional (PostgreSQL 16)

Las 4 tablas de `v1.0.0` (`subjects`, `topics`, `study_sessions`, `session_applied_topics`) **permanecen intactas**. Se añaden **7 tablas nuevas**:

```mermaid
erDiagram
    USER_PROFILE {
        int id PK "Perfil único local (id = 1)"
        varchar display_name
        varchar active_title "Título equipado"
        int coins_balance "Monedas de sesión (>= 0)"
        int pity_counter "Cofres consecutivos sin Épico+ (0 a 10)"
        varchar active_ui_theme "Tema visual equipado"
        varchar active_pomodoro_sound "Sonido ambiental equipado"
        int weekly_days_goal "Meta flexible semanal (default 4)"
        timestamptz updated_at
    }

    COSMETIC_ITEMS {
        int id PK
        varchar code UK "Identificador estable (ej. hat_wizard_01)"
        varchar name
        varchar category "hat | outfit | accessory | desk_pet | frame | ui_theme | chart_palette | pomodoro_sound"
        varchar rarity "comun | raro | epico | legendario"
        int shop_price "Precio en monedas (nullable si es exclusivo de cofre)"
        varchar asset_ref "Referencia SVG/CSS/audio"
        boolean is_active
    }

    USER_INVENTORY {
        int id PK
        int item_id FK "cosmetic_items.id"
        boolean is_shiny "Variante Lúcida / Shiny"
        boolean is_equipped
        int quantity "Copias acumuladas (>= 1)"
        timestamptz acquired_at
    }

    CHEST_REWARDS {
        int id PK
        int session_id FK "study_sessions.id (ON DELETE CASCADE)"
        varchar status "pending | opened"
        varchar guaranteed_min_rarity "comun | raro | epico"
        numeric rarity_boost "Bono acumulado de rareza (0.00 a 0.30)"
        numeric shiny_probability "Probabilidad final Shiny (0.03 a 0.18)"
        varchar rolled_rarity "Resultado al abrir (nullable)"
        boolean rolled_shiny "Si salió variante Shiny"
        int awarded_item_id FK "cosmetic_items.id (nullable)"
        int duplicate_coins_refund "Monedas si ya poseía esa variante"
        timestamptz created_at
        timestamptz opened_at
    }

    ACHIEVEMENTS {
        int id PK
        varchar code UK "ej. arquitecto_esquemas"
        varchar name
        text description
        varchar reward_title "Título desbloqueable opcional"
        int reward_coins "Monedas al desbloquear"
    }

    USER_ACHIEVEMENTS {
        int achievement_id PK,FK "achievements.id"
        timestamptz unlocked_at
        jsonb evidence_snapshot "Conteo o sesión que disparó el logro"
    }

    EXPERIMENTAL_MODULE_DEFINITIONS {
        int id PK
        varchar key UK "ej. sleep_hours | study_location | jol_prediction"
        varchar label
        varchar field_type "number | select | boolean"
        jsonb options "Opciones si es select"
        boolean is_active
        int min_sample_size "Por defecto 15"
        timestamptz created_at
    }

    COSMETIC_ITEMS ||--o{ USER_INVENTORY : "posee"
    COSMETIC_ITEMS ||--o{ CHEST_REWARDS : "otorga"
    ACHIEVEMENTS ||--o| USER_ACHIEVEMENTS : "desbloquea"
```

### Decisiones de integridad en `v2.0.0`
- **Separar generación de cofre (`status = pending`) de su apertura (`status = opened`):** Al cerrar una sesión se guarda el cofre con sus parámetros objetivos ya congelados (`guaranteed_min_rarity`, `rarity_boost`, `shiny_probability`). El usuario puede abrirlo inmediatamente con animación o más tarde desde el inventario sin riesgo de doble apertura ni manipulación desde el cliente.
- **Reembolso justo de duplicados (`duplicate_coins_refund`):** Si un cofre otorga una combinación `(item_id, is_shiny)` ya poseída, incrementa `quantity` y entrega monedas según rareza (`Común: 20`, `Raro: 50`, `Épico: 120`, `Legendario: 300`; $\times 2$ si es *Shiny*) para gastar libremente en la tienda.
- **Perfil único (`id = 1`):** Mantiene el sistema libre de fricción de login local, pero con estructura relacional lista si en el futuro se quisiera multiusuario.

---

## 4. Especificación Matemática de Gamificación (`app/gamification.py`)

Todas las funciones aleatorias reciben un objeto `rng: random.Random | None = None` inyectable para que las pruebas unitarias sean **100% deterministas**.

### 4.1 Generación de Cofres por Sesión (`build_session_chests`)
- **Cantidad de cofres base:** `max(1, duration_minutes // 25)` (con tope diario de fatiga: máximo `4` cofres generables por día para evitar farmeo artificial).
- **Monedas de sesión:** `10` monedas base por cada bloque de 25 min completado (máximo `100`/día), totalmente neutras a IA y esfuerzo.
- **Piso mínimo garantizado (`guaranteed_min_rarity`):**
  - `raro` si `timer_mode == "pomodoro_to_flow"` y `duration_minutes >= 50`.
  - `comun` en cualquier otro caso.
- **Bono de rareza (`rarity_boost`):**
  - `+0.10` si `was_in_optimal_window` es `True`.
  - `+0.05` si `daily_sequence_type == "interleaved_related"`.
  - Tope máximo: `0.20`.
- **Probabilidad *Shiny / Lúcida* (`shiny_probability`):**
  - Base: `0.03` ($3\%$).
  - `+0.05` si `delayed_recall_check is not None` (incluso si fue `forgot`).
  - `+0.10` si `was_in_optimal_window` es `True`.
  - Tope máximo: **`0.18`** ($18\%$).
- **Candado Anti-Trampa explícito:** La firma de `build_session_chests` **no recibe** `ai_delegation_level` ni `perceived_effort` como parámetros. Así es estructuralmente imposible castigar la honestidad.

### 4.2 Algoritmo de Apertura con *Pity System* (`roll_chest_reward`)
1. **Pesos base de rareza:**
   - `comun`: `0.65`, `raro`: `0.25`, `epico`: `0.08`, `legendario`: `0.02`.
2. **Aplicación de `rarity_boost`:** Se transfiere masa de probabilidad desde `comun` hacia `raro` ($60\%$ del boost), `epico` ($30\%$) y `legendario` ($10\%$).
3. **Aplicación del *Pity System*:**
   - Si `pity_counter >= 10` (10 cofres consecutivos sin `epico` o `legendario`), el cofre #11 garantiza al menos `epico` (`epico: 0.80`, `legendario: 0.20`).
4. **Aplicación de `guaranteed_min_rarity`:** Si el resultado fue inferior al piso garantizado (ej. `raro` en `Pomodoro -> Flow` $\ge 50$ min), se eleva al piso garantizado.
5. **Actualización de `pity_counter`:** Si el resultado final es `epico` o `legendario`, `pity_counter` se reinicia a `0`; si no, `pity_counter + 1`.
6. **Tirada *Shiny* independiente:** `is_shiny = rng.random() < shiny_probability`.
7. **Selección de ítem:** Elige uniformemente un `CosmeticItem` activo de la rareza obtenida.

### 4.3 Catálogo Inicial de Logros (`evaluate_achievements`)
| Código | Nombre | Condición objetiva en BD | Recompensa |
| :--- | :--- | :--- | :--- |
| `arquitecto_esquemas` | *Arquitecto de Esquemas* | $\ge 10$ sesiones con `timer_mode == "pomodoro_to_flow"` | Título + `100` monedas |
| `puente_conceptual` | *Puente Conceptual* | $\ge 5$ registros de Transferencia Aplicada entre materias distintas | Título + `150` monedas |
| `mente_en_papel` | *Mente en Papel* | $\ge 15$ sesiones `paper_and_screen` con retención diferida exitosa (`good` o `effortful_ok`) | Título + `120` monedas |
| `rescatista_olvido` | *Rescatista del Olvido* | $\ge 10$ sesiones con `was_in_optimal_window == True` | Título + `120` monedas |
| `fracaso_productivo` | *Fracaso Productivo* | Al menos 1 tema que tuvo una sesión con `perceived_effort == "me_atore"` y posteriormente una sesión con `delayed_recall_check == "good"` | Título + `150` monedas |

---

## 5. Reglas de Higiene Estadística del Laboratorio Experimental

1. **Almacenamiento en `study_sessions.experimental_modules`:**
   ```json
   {
     "schema_version": "exp_v1",
     "values": {
       "sleep_hours": 7.5,
       "study_location": "biblioteca"
     }
   }
   ```
2. **Regla de muestra mínima ($n \ge 15$):** El endpoint `GET /api/lab/analytics` cuenta las sesiones que tienen valor válido para cada variable experimental activa:
   - Si `sample_size < min_sample_size` (`15`), devuelve `unlocked: false`, `sample_size: k`, `remaining: 15 - k` y `series: []` (la UI muestra una barra de progreso sobria: *"Recopilando muestra: 8 / 15 sesiones"* sin graficar ruido).
   - Al alcanzar $n \ge 15$, devuelve `unlocked: true` y el cruce de retención diferida y duración promedio agrupado por los valores de la variable experimental.
3. **Visualizaciones nativas del Laboratorio (siempre visibles con su tamaño de muestra $n$):**
   - **Visualización 6 (*Small Multiples* Secuencia y Soporte):** Compara `Tasa de Retención Diferida` en Panel A (`Bloqueado` vs `Entrelazado Relacionado` vs `Entre Materias`) y Panel B (`Papel + pantalla` vs `Solo pantalla`), mostrando media, rango/intervalo y $n$ por grupo.
   - **Visualización 7 (Grafo de Evolución y Transferencia):** Devuelve `nodes` (temas con materia, color, `mastery_tier` y conteo de transferencias) y `edges` diferenciados por tipo (`parent_evolution` para `Viene de...` y `applied_transfer` para `Aplicado en...`).

---

## 6. Contratos REST Adicionales (`/api/profile`, `/api/chests`, `/api/shop`, `/api/lab`)

| Método | Ruta | Propósito | Respuesta |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/profile` | Devuelve perfil, nivel/progreso de Avatar, monedas, `pity_counter`, cosméticos equipados y conteo de cofres pendientes. | `200 OK` |
| `PUT` | `/api/profile` | Actualiza `display_name`, `weekly_days_goal`, `active_title`, `active_ui_theme` o `active_pomodoro_sound` (validando propiedad en inventario). | `200 OK` o `400` |
| `GET` | `/api/chests/pending` | Lista cofres pendientes por abrir con sus bonos objetivos ganados. | `200 OK` |
| `POST` | `/api/chests/{id}/open` | Abre un cofre pendiente en transacción ACID: ejecuta `roll_chest_reward`, actualiza `pity_counter`, inventario y reembolso de monedas si es duplicado. | `200 OK`, `404`, `409` |
| `GET` | `/api/inventory` | Lista cosméticos desbloqueados (con indicador `is_shiny`, `quantity` e `is_equipped`). | `200 OK` |
| `POST` | `/api/inventory/{id}/equip` | Equipa o desequipa un cosmético (desequipando previamente otro de la misma `category`). | `200 OK` o `404` |
| `GET` | `/api/shop` | Lista catálogo comprable con monedas de sesión e indica cuáles ya posee el usuario. | `200 OK` |
| `POST` | `/api/shop/{item_id}/buy` | Compra un ítem verificando saldo suficiente (`400` si no alcanza) en transacción ACID. | `201 Created`, `400`, `404` |
| `GET` | `/api/achievements` | Lista todos los logros con progreso actual (`current / target`) y fecha de desbloqueo. | `200 OK` |
| `GET` | `/api/lab/modules` | Lista definiciones de módulos experimentales (activos e inactivos). | `200 OK` |
| `POST` | `/api/lab/modules` | Crea una nueva variable experimental temporal (`key`, `label`, `field_type`, `options`). | `201 Created` o `409` |
| `PATCH` | `/api/lab/modules/{id}` | Activa o desactiva un módulo experimental sin borrar datos históricos en `JSONB`. | `200 OK` o `404` |
| `GET` | `/api/lab/analytics` | Devuelve Paneles *Small Multiples* (Secuencia + Soporte) y análisis de módulos experimentales respetando $n \ge 15$. | `200 OK` |
| `GET` | `/api/lab/topic-graph` | Devuelve nodos y aristas (`parent_evolution` y `applied_transfer`) para el Grafo de Evolución y Transferencia. | `200 OK` |

---

## 7. Mapa de Versionado SemVer (`v1.1.0` → `v2.0.0`)

| Etiqueta | Hito de cierre | Qué garantiza ese punto del historial |
| :--- | :--- | :--- |
| **`v1.1.0`** | **Fases V2-1 y V2-2** | Motor puro de cofres/*Pity*/*Shiny*/logros probado + tablas nuevas y API de gamificación en verde. |
| **`v1.2.0`** | **Fase V2-3** | Avatar personalizable, apertura animada de cofres, tienda interna, temas de UI y logros integrados en el navegador. |
| **`v1.3.0`** | **Fase V2-4** | Pestaña Laboratorio completa: módulos experimentales dinámicos ($n \ge 15$), *Small Multiples* y Grafo de Transferencias. |
| **`v2.0.0`** | **Fase V2-5** | Suite completa de pruebas (v1 + v2), persistencia verificada, seed enriquecido y documentación final v2.0.0. |

---

## 8. Plan de Implementación Paso a Paso (Fases V2-1 a V2-5)

---

### Fase V2-1: Motor Puro de Cofres Gacha, Pity, Shiny y Logros

**Objetivo:** Implementar y probar toda la matemática de recompensas variables y logros de forma 100% aislada y reproducible antes de tocar la base de datos.

#### Paso V2-1.1 — Implementar `app/gamification.py`
- [ ] Crear `app/gamification.py` (solo librería estándar: `enum`, `dataclasses`, `random`):
  1. `CosmeticCategory`, `ItemRarity`, `ChestSpec`, `ChestRollResult`, `AchievementProgress`.
  2. `build_session_chests(duration_minutes, daily_chests_already_granted, timer_mode, delayed_recall_check, was_in_optimal_window, daily_sequence_type)` → devuelve lista de `ChestSpec` + `coins_earned` (sin recibir `ai_delegation_level` ni `perceived_effort`).
  3. `roll_chest_reward(spec, pity_counter, available_items_by_rarity, rng=None)` → aplica pesos base, `rarity_boost`, *Pity* en `#11`, piso garantizado, tirada *Shiny* y cálculo de reembolso por duplicado.
  4. `evaluate_achievement_metrics(metrics_snapshot)` → evalúa los 5 logros iniciales de ciencia del aprendizaje.
- [ ] **Por qué importa:** Inyectar `rng: random.Random` convierte una mecánica probabilística en código 100% determinista para pruebas automáticas.
- [ ] **Criterio de verificación:** `app/gamification.py` no importa FastAPI ni SQLAlchemy y su firma impide estructuralmente penalizar por IA o esfuerzo.
- [ ] **Commit sugerido:**
  ```text
  feat(gamificacion): implementar motor puro de cofres gacha, pity system, shiny y logros
  ```

#### Paso V2-1.2 — Pruebas unitarias deterministas (`tests/test_gamification.py`)
- [ ] Crear `tests/test_gamification.py` verificando:
  - Tope diario de cofres (`4`/día) y monedas (`100`/día).
  - Piso mínimo `Raro` en `Pomodoro -> Flow` $\ge 50$ min incluso con tirada RNG baja.
  - Activación exacta del *Pity System* cuando `pity_counter == 10` (siempre devuelve `epico` o `legendario` y reinicia contador a `0`).
  - Tope máximo de probabilidad *Shiny* en `0.18` (`18%`).
  - Distribución estadística aproximada con 10,000 simulaciones usando `random.Random(42)` dentro de tolerancia esperada.
  - Desbloqueo exacto de los 5 logros (*Arquitecto de Esquemas*, *Puente Conceptual*, *Mente en Papel*, *Rescatista del Olvido*, *Fracaso Productivo*).
- [ ] **Criterio de verificación:** `docker compose exec app pytest tests/test_gamification.py -v` pasa al `100%`.
- [ ] **Commit sugerido:**
  ```text
  test(gamificacion): añadir pruebas deterministas para cofres, pity, shiny y logros
  ```

---

### Fase V2-2: Persistencia y API de Perfil, Cofres, Inventario, Tienda y Logros

**Objetivo:** Añadir las tablas de gamificación a PostgreSQL, enganchar la emisión automática de cofres al guardar sesiones y exponer todos los endpoints REST.

#### Paso V2-2.1 — Modelos ORM y catálogo seed de cosméticos y logros
- [ ] Añadir a `app/models.py` los modelos `UserProfile`, `CosmeticItem`, `UserInventory`, `ChestReward`, `Achievement`, `UserAchievement` y `ExperimentalModuleDefinition`.
- [ ] Crear `data/gamification_catalog.json` con el catálogo inicial de ítems (mínimo 4–6 por rareza, cubriendo ropa, accesorios, acompañantes de escritorio, 3 temas de UI y 3 sonidos de Pomodoro) y los 5 logros iniciales.
- [ ] Ampliar `app/seed.py` con carga idempotente del perfil `id=1`, catálogo de cosméticos y catálogo de logros (si ya existen códigos, no duplica).
- [ ] **Por qué importa:** Separar el catálogo de cosméticos/logros en JSON facilita añadir nuevos premios en el futuro sin modificar lógica Python.
- [ ] **Criterio de verificación:** Tras reiniciar el contenedor, `\dt` en `psql` muestra las 11 tablas completas y `SELECT count(*) FROM cosmetic_items;` devuelve el catálogo completo sin duplicarse al reiniciar.
- [ ] **Commit sugerido:**
  ```text
  feat(db): añadir tablas de perfil, cofres, inventario, logros y módulos experimentales
  ```

#### Paso V2-2.2 — Integrar emisión de cofres en `POST /api/sessions` y crear `app/routers/gamification.py`
- [ ] Ampliar `POST /api/sessions` para que, dentro de la misma transacción ACID al crear una sesión:
  1. Genere y guarde los `ChestReward` (`status="pending"`) y sume `coins_earned` a `UserProfile`.
  2. Evalúe logros pendientes y registre en `UserAchievement` cualquier logro recién desbloqueado (devolviendo en la respuesta `chests_granted` y `newly_unlocked_achievements`).
- [ ] Crear `app/routers/gamification.py` con `/api/profile`, `/api/chests/pending`, `/api/chests/{id}/open`, `/api/inventory`, `/api/inventory/{id}/equip`, `/api/shop`, `/api/shop/{item_id}/buy` y `/api/achievements`.
- [ ] Escribir pruebas de integración en `tests/test_gamification.py` (evitar doble apertura `409`, compra sin saldo `400`, reembolso de duplicados, equipar ítems exclusivos por categoría).
- [ ] Actualizar `APP_VERSION = "1.1.0"` en `app/config.py`.
- [ ] **Criterio de verificación:** Toda la suite `pytest -v` pasa al `100%` y el ciclo completo *crear sesión → abrir cofre → equipar ítem → comprar en tienda* funciona desde `/docs`.
- [ ] **Commit sugerido y tag de hito:**
  ```text
  feat(gamificacion): implementar API de perfil, apertura de cofres, inventario, tienda y logros
  ```
  ```bash
  git tag -a v1.1.0 -m "Hito v1.1.0: motor de cofres, pity, inventario, tienda y logros en backend"
  ```

---

### Fase V2-3: Interfaz de Avatar, Apertura de Cofres, Cosméticos de UI y Logros

**Objetivo:** Dar vida visual a la capa motivacional *White Hat* (propiedad, sorpresa y logros) sin distraer ni saturar el Dashboard analítico principal.

#### Paso V2-3.1 — Renderizador de Avatar y Temas de Interfaz (`app/static/js/avatar.js`)
- [ ] Crear `app/static/js/avatar.js` que componga el avatar mediante capas SVG modulares (`base` + `outfit` + `hat` + `accessory` + `desk_pet` + `frame`, con efecto brillo CSS si algún ítem equipado es `is_shiny`).
- [ ] Aplicar dinámicamente `active_ui_theme` (variables CSS en `:root`) y `active_pomodoro_sound` (Web Audio API o audio ligero al finalizar bloque en `timer.js`).
- [ ] **Por qué importa:** Usar capas SVG y variables CSS evita dependencias pesadas y mantiene un rendimiento instantáneo.
- [ ] **Criterio de verificación:** Equipar un tema visual o accesorio *Shiny* actualiza la barra superior y la paleta de la app de inmediato y persiste tras recargar.
- [ ] **Commit sugerido:**
  ```text
  feat(ui): implementar renderizador modular SVG del avatar y temas dinámicos de interfaz
  ```

#### Paso V2-3.2 — Pestaña de Perfil/Cofres/Tienda y cierre de `v1.2.0` (`app/static/js/gamification.js`)
- [ ] Añadir pestaña `Perfil y Recompensas` en `index.html` y conectar `app/static/js/gamification.js`:
  - Indicador discreto de cofres pendientes en la barra superior (sin urgencia ni contadores regresivos).
  - Modal de apertura de cofre con revelación clara de rareza (`Común` / `Raro` / `Épico` / `Legendario`), efecto especial *Shiny / Lúcido*, barra transparente de *Pity* (`X / 10`) y aviso de monedas si fue duplicado.
  - Vistas limpias de **Inventario (Equipar)**, **Tienda con Monedas de Sesión** y **Galería de Logros y Títulos**.
- [ ] Actualizar `APP_VERSION = "1.2.0"` en `app/config.py`.
- [ ] **Criterio de verificación:** Tras registrar una sesión, aparece el cofre pendiente, se abre con animación, se equipa el objeto ganado y el saldo de monedas/logros se sincroniza sin errores en consola.
- [ ] **Commit sugerido y tag de hito:**
  ```text
  feat(ui): añadir apertura de cofres, inventario, tienda interna y galería de logros
  ```
  ```bash
  git tag -a v1.2.0 -m "Hito v1.2.0: avatar personalizable, cofres gacha, tienda y logros en UI"
  ```

---

### Fase V2-4: Pestaña de Laboratorio Experimental y Grafo de Transferencias

**Objetivo:** Habilitar la extensibilidad longitudinal anti-obsolescencia y las 2 visualizaciones exploratorias secundarias del Blueprint.

#### Paso V2-4.1 — API del Laboratorio y Grafo de Temas (`app/routers/lab.py` y `tests/test_lab.py`)
- [ ] Implementar `app/routers/lab.py`:
  - CRUD de `experimental_module_definitions` (`GET`, `POST`, `PATCH`).
  - `GET /api/lab/analytics`: devuelve Panel A y Panel B de *Small Multiples* (Secuencia y Soporte con media, rango y $n$) y evaluación de cada módulo experimental aplicando **estrictamente la regla $n \ge 15$**.
  - `GET /api/lab/topic-graph`: devuelve `nodes` (temas con su materia, color, `mastery_tier` y número de transferencias) y `edges` (`parent_evolution` + `applied_transfer`).
- [ ] Actualizar el formulario de `POST /api/sessions` en el backend para validar los campos activos dentro de `experimental_modules` cuando existan módulos encendidos.
- [ ] Crear `tests/test_lab.py` verificando: bloqueo con $n = 14$ (`unlocked: false`), desbloqueo exacto al llegar a $n = 15$ (`unlocked: true`), y construcción correcta de nodos y aristas del grafo.
- [ ] **Criterio de verificación:** `pytest tests/test_lab.py -v` pasa al `100%`.
- [ ] **Commit sugerido:**
  ```text
  feat(laboratorio): implementar API de módulos experimentales con regla n>=15 y grafo de temas
  ```

#### Paso V2-4.2 — Interfaz de Laboratorio, *Small Multiples* y Grafo (`app/static/js/lab.js`)
- [ ] Añadir pestaña `Laboratorio` en `index.html` y crear `app/static/js/lab.js`:
  - Gestor para activar/desactivar módulos experimentales por temporadas (y renderizado automático de esos campos opcionales en el modal Post-sesión solo cuando estén activos).
  - **Visualización 6 (*Small Multiples*):** Dos paneles paralelos con Chart.js comparando `Tasa de Retención Diferida` por secuencia (`Bloqueado` / `Entrelazado Relacionado` / `Entre Materias`) y por soporte (`Papel + pantalla` / `Solo pantalla`), mostrando explícitamente `n = X` en cada grupo.
  - **Visualización 7 (Grafo de Evolución y Transferencia):** Renderizado SVG/Canvas ligero de nodos por tema conectados por flechas `Viene de...` y `Aplicado en...`, destacando con mayor luminosidad los conceptos que lograron transferencia entre materias distintas.
  - Tarjetas de módulos experimentales mostrando progreso `k / 15` mientras están bloqueados y gráfica de cruce al desbloquearse.
- [ ] Actualizar `APP_VERSION = "1.3.0"` en `app/config.py`.
- [ ] **Criterio de verificación:** Activar un módulo experimental lo muestra en el modal de cierre, guarda los datos en `JSONB`, respeta el candado `n < 15` y las visualizaciones 6 y 7 renderizan sin errores.
- [ ] **Commit sugerido y tag de hito:**
  ```text
  feat(ui): implementar pestaña Laboratorio con módulos experimentales, small multiples y grafo de temas
  ```
  ```bash
  git tag -a v1.3.0 -m "Hito v1.3.0: laboratorio experimental con umbral n>=15 y grafo de transferencias"
  ```

---

### Fase V2-5: Verificación Integral, Pruebas E2E y Liberación `v2.0.0`

**Objetivo:** Confirmar que todas las capacidades de `v1.0.0` y `v2.0.0` conviven limpiamente, actualizar documentación y sellar el lanzamiento mayor `v2.0.0`.

#### Paso V2-5.1 — Verificación integral, persistencia y documentación final
- [ ] Ejecutar toda la suite (`test_domain.py`, `test_api.py`, `test_gamification.py`, `test_lab.py`) dentro del contenedor `app`: `docker compose exec app pytest -v`.
- [ ] Probar reconstrucción desde volumen limpio (`docker compose down -v && docker compose up -d --build`) y persistencia tras reinicio (`docker compose down && docker compose up -d`).
- [ ] Actualizar `README.md` incorporando las nuevas vistas (`Perfil y Recompensas` y `Laboratorio`) y endpoints de `v2.0.0`.
- [ ] Actualizar `APP_VERSION = "2.0.0"` en `app/config.py`.
- [ ] **Criterio de verificación:** `git status` limpio, 100% de pruebas en verde, 11 tablas verificadas en PostgreSQL y flujos v1 + v2 probados de extremo a extremo.
- [ ] **Commit y tag de lanzamiento:**
  ```text
  chore(release): preparar versión estable v2.0.0 con gamificación ética y laboratorio
  ```
  ```bash
  git tag -a v2.0.0 -m "Lanzamiento Heurix v2.0.0: gamificación ética, cofres, avatar y laboratorio"
  ```
