# Contexto de Investigación — Gamificación Ética y Economía RPG (`HU-010`)

**Estado:** Implementado y publicado (`HU-010` — `v2.0.0` MVP en `main`, 5 decisiones de Sección 6 cerradas)  
**Fecha:** 2026-12-12  
**Producto:** **Heurix (`HX`)** (`v2.0.0` en `main` / `stable/`)  
**Complementa a:** [`docs/CONTEXTO_FUENTES.md`](CONTEXTO_FUENTES.md) *(Estudio)* y [`docs/CONTEXTO_FUENTES_TRABAJO.md`](CONTEXTO_FUENTES_TRABAJO.md) *(Trabajo intelectual, Energía e IA)*  
**Audita y actualiza:** [`docs/GUIA_DESARROLLO_V2.md`](GUIA_DESARROLLO_V2.md) *(borrador original `v1.0`)*

---

## 1. Propósito, alcance e invariantes

Antes de escribir código o crear nuevas migraciones Alembic para **`HU-010`**, este documento reúne la investigación de fuentes (psicología motivacional, economía de juegos, neurobiología de la fatiga y *Solo Live-Ops*) para diseñar una **gamificación ética, escalable y compatible con Estudio + Trabajo intelectual**.

### Decisiones de alcance acordadas previamente
- **Escalabilidad por fases (sin frenarse por ilustración):**
  - **MVP `v2.0` (100 % determinista, sin gacha ni arte custom):** Progresión RPG visible (nivel + ramas Estudio/Trabajo), economía multimoneda extensible, iconografía ligera con **emojis** y catálogo inicial enfocado en **Temas visuales de UI** (más allá de *Tokyo Night*) + **Títulos equipables** + **Logros con hitos raros** (Estudio y Trabajo).
  - **Fases futuras `v2.1+` (compatibles desde el modelo de datos):** Cofres/Gacha ético (*pity*, *shiny*, protección de duplicados), **Avatares personalizables**, álbum/compendio coleccionable, paletas/sonidos y **Solo Live-Ops** (eventos/temporadas/contratos 100 % offline sin FOMO).
- **Separación de historias:** `HU-010` queda 100 % enfocada en Gamificación Ética y Economía RPG. El **Laboratorio Experimental** del borrador `GUIA_DESARROLLO_V2.md` se separa en su propia HU independiente para evaluar después.
- **Invariantes innegociables de Heurix:** captura `< 15 s`, **Honestidad Protegida** (nunca penalizar olvido, `"Me atoré"`, interrupciones ni IA Nivel 3), cero rachas diarias punitivas, cero FOMO y operación **100 % local/offline**.

> **Regla de filtro:** Ninguna mecánica, fórmula o tabla nueva entra a Heurix si no responde al menos una Pregunta Semilla de la Sección 2 con respaldo empírico o de diseño sólido.

---

## 2. Preguntas Semilla (filtro de diseño)

### Eje A — Economía multimoneda determinista y progresión RPG (MVP `v2.0`)
1. ¿Qué acciones objetivas deben otorgar **Monedas generales**, **Esencia de Estudio**, **Esencia de Trabajo** y **Gemas raras** para premiar tanto Estudio como Trabajo sin romper la Honestidad Protegida ni incentivar sesiones falsas o fraccionamiento artificial?
2. ¿Cómo diseñar la progresión RPG (curvas de nivel, visibilidad de experiencia, títulos y logros con **hitos raros**) para que ambos modos se sientan igual de valiosos y reflejen progreso real sin generar ansiedad?
3. ¿Qué principios arquitectónicos permiten que esta economía determinista (billeteras multimoneda, catálogo e inventario) sea fácilmente extensible a futuro para enchufar **gacha/cofres** y **avatares** sin migraciones destructivas?

### Eje B — Recompensas MVP sin arte complejo y coleccionismo/gacha futuro (`v2.1+`)
4. En una primera fase basada en **emojis y personalización de UI** (sin ilustraciones custom), ¿cómo diseñar **Temas visuales de UI** (más allá de *Tokyo Night*), **Títulos** y **Logros con hitos raros** para que realmente generen deseo de desbloqueo y pertenencia?
5. *(Capa futura `v2.1+` cuando exista diseño de objetos/personajes)* ¿Qué parámetros de **gacha ético** (*pity system*, rarezas, variantes *shiny*) y qué manejo de **ítems repetidos** (reembolso en monedas/gemas, mejora de nivel, *crafting* o fusión) mantienen la emoción a largo plazo sin caer en FOMO ni sensación de desperdicio?

### Eje C — Ritmo anti-burnout y retención a largo plazo *(abierto a evidencia)*
6. ¿Qué mecanismos con evidencia sólida premian mejor la constancia sostenible y el descanso (p. ej. topes suaves diarios, *Rested XP*, metas semanales flexibles u otras alternativas) en lugar de incentivar el sobretrabajo?
7. ¿Qué dinámicas previenen eficazmente el decaimiento de la novedad (*novelty decay*) después del primer mes de uso en una aplicación de un solo usuario?

### Eje D — Eventos y temporadas para un solo usuario (*Solo Live-Ops*, capa futura `v2.1+`)
8. ¿Qué formatos de eventos automáticos, temporadas rotativas o contratos/retos personales voluntarios pueden correr **100 % offline** para que la app se sienta "viva" durante el año sin castigar ni generar FOMO si el usuario deja de usarla una o dos semanas?

---

## 3. Síntesis de Evidencia por Eje

### Eje A — Economía multimoneda determinista y progresión RPG *(Preguntas 1, 2 y 3)*

#### Hallazgos clave
- **[Evidencia académica] Naturaleza informacional vs. controladora de las recompensas:** Según la Teoría de la Evaluación Cognitiva (CET) y la Teoría de la Integración Organísmica (OIT) (*Deci & Ryan, 1985; Ryan & Deci, 2000; Jedel & Palmquist, 2026, CHI '26*), toda recompensa virtual posee un aspecto *informacional* (retroalimentación sobre competencia y esfuerzo) y uno *controlador* (presión externa). Para evitar el efecto de sobrejustificación y la regulación introyectada, las recompensas deben estructurarse como hitos informacionales contingentes al desempeño y la maestría, no como premios mecánicos por tiempo bruto o clics.
- **[Evidencia académica] Ley de Goodhart y riesgo de fraccionamiento/farming:** *Goodhart (1984)* advierte que cuando una métrica (XP o monedas) se convierte en el objetivo, los usuarios optimizan el número en lugar del aprendizaje real (repitiendo tareas fáciles o dejando cronómetros corriendo). Como mitigación sin vigilancia invasiva, los reportes proponen decaimiento no lineal tras ~4 horas diarias.
- **[Industria / Diseño de juegos] Transparencia económica frente a múltiples monedas:** *Clash Royale* es citado como ejemplo de patrón oscuro por emplear economías multimoneda entrelazadas (*Gold, Gems, Elite Wild Cards, Trade Tokens, Season Tokens*) con fricción de conversión que oculta el valor real y aumenta la carga cognitiva. Como alternativa ética, el reporte de síntesis propone un modelo transparente de **2 divisas** (*Focus Points* y *Knowledge Essence*). Yu-kai Chou (*Actionable Gamification*) enfatiza que los *Puntos Intercambiables* pierden legitimidad si no se calibra estrictamente la proporción esfuerzo-tiempo-recompensa.
- **[Industria / Diseño de juegos] Progresión dual Estudio + Trabajo y Honestidad Protegida:** Heurix `v1.2.0` ya separa `mastery_xp_earned = 0` en modo `work` (sin contaminar métricas DSR de memoria) y otorga `avatar_xp_earned` por sesión registrada con honestidad, con tope saludable ~4 h/día y sin restar XP por reportar `"Me atoré"`, interrupciones o IA Nivel 3.
- **[Evidencia académica] + [Arquitectura del proyecto] Curvas, logros y extensibilidad:** *Sailer et al. (2017)* demostraron experimentalmente que insignias, puntos y barras de progreso satisfacen la necesidad psicológica de **competencia** cuando ofrecen retroalimentación clara. En el proyecto, `GUIA_DESARROLLO_V2.md` establece la curva polinomial $100 \times L^{1.45}$, la separación estricta entre `app/domain.py` y `app/gamification.py`, catálogos desacoplados en JSON y tablas aditivas sin tocar `study_sessions`.

#### Matices, contradicciones y huecos de evidencia
- **Tensión 4 monedas vs. modelo simple (2 divisas):** La Pregunta 1 plantea 4 divisas, mientras la literatura de diseño advierte que multiplicar divisas añade carga extraña (*Sweller, 1988*) y exige balancear *sources & sinks* independientes (*LiveOps Strategy, 2026*).
- **Tensión entre verificación cualitativa y captura `< 15 s`:** El reporte *Architectural Framework for Cognitive Ergonomics* sugiere exigir notas previas de intención y resúmenes de 30–60 s contra Goodhart, lo cual viola el invariante `< 15 s` de Heurix.
- **Huecos de evidencia en el cuaderno:** No hay estudios empíricos que comparen 2 vs. 4 divisas transparentes sin conversión en apps de productividad, ni curvas de nivel RPG específicas equilibrando estudio y trabajo, ni patrones académicos de modelado SQL de billeteras.

---

### Eje B — Recompensas MVP sin arte complejo y coleccionismo/gacha futuro *(Preguntas 4 y 5)*

#### Hallazgos clave
- **[Evidencia académica] Logros, personalización y carga cognitiva:** *Mayrhofer et al. (2026)* ($n = 392$) encontraron que coleccionar logros e insignias activa tanto motivación intrínseca (perfiles *Achievers*) como extrínseca (perfiles *Players*). *Sailer et al. (2017)* advierten que una "dosis débil" de personalización sin impacto real no mejora la autonomía. *Peters & Calvo (2022)* (estrategia S14 basada en SDT) subrayan que colores excesivos, gráficos decorativos o animaciones distractivas perjudican la concentración.
- **[Industria / Diseño de juegos] Recompensas sin ilustraciones custom:** El reporte *Structural Architecture of Digital Collection Systems* recomienda para apps minimalistas recompensas ambientales discretas: **temas oscuros de UI**, iconos limpios, paisajes sonoros sutiles y estados visuales sobrios. *Chou* critica las insignias triviales y exige hitos reales de esfuerzo (*Core Drive 2*). Datos de industria de *Revolut* indican que usuarios que personalizan su espacio digital tienen un 40 % más de probabilidad de regresar en los primeros 30 días.
- **[Evidencia académica] Umbral ético de frecuencia en Gacha:** *Thavamuni et al. (2025)* analizaron tiradas de *Genshin Impact* ($N$ promedio de $61.5$ intentos para 5★ con *hard pity* en 90) mediante *Game Refinement Theory* y concluyeron que superar **$\approx 55$ intentos** cruza hacia riesgo de compulsión similar al juego de azar; recomiendan *hard pity* muy por debajo de ese umbral (idealmente $\le 30\text{–}40$ o menor) y transparencia total de frecuencias.
- **[Industria / Diseño de juegos] Parámetros de gacha ético, *Shiny* y repetidos:**
  - Separar progreso determinista (*Main Road*) de cosméticos (*Scenic Overlooks*), tasa base generosa ($p_0 = 5\%$), *soft pity* corto (15) y *hard pity* corto (10–20).
  - Tres mecanismos para repetidos: (1) **Protección histórica de duplicados** (*Hearthstone*: no repite ítems dentro de una rareza hasta completar el set histórico); (2) **Reciclaje automático (*Dusting*)** a moneda de tienda; (3) **Fusión/mejora de nivel** (*Clash Royale*); más variantes **Shiny / ediciones** (*Pokémon*, *Balatro* Foil/Holo/Polychrome/Negative) que multiplican metas *endgame* ($N_{\text{base}} \times M_{\text{variantes}}$) sin bloquear lo básico.
- **[Comunidad / Foros] Consenso no depredador (`r/gamedesign`):** Cero dinero real, *pity timer* claro, tasas altas, ausencia de FOMO temporal y compensación útil por repetidos.

#### Matices, contradicciones y huecos de evidencia
- *5 Ethical Gamification Principles (2026)* prefiere recompensas fijas/deterministas y tolera el azar únicamente si es cosmético y sin dinero.
- **Hueco de evidencia:** El cuaderno no contiene estudios empíricos específicos sobre el deseo de desbloqueo generado por **emojis, temas de color de UI o títulos de texto** sin ilustraciones custom.

---

### Eje C — Ritmo anti-burnout y retención a largo plazo *(Preguntas 6 y 7)*

#### Hallazgos clave
- **[Evidencia académica] Techo biológico del foco (~4 h/día) y residuo de atención:** *Ericsson et al. (1993)* identificaron un techo aproximado de **3.5 a 4 horas diarias** de práctica deliberada intensa; *Wiehler et al. (2022)* documentaron fatiga metabólica prefrontal (acumulación de glutamato a las 6.25 h); *Tononi & Cirelli (2004, 2014, 2022)* explican la homeostasis sináptica dependiente del sueño. *Leroy (2009)*, *Leroy & Glomb (2018)* y *Rubinstein et al. (2001)* demuestran que cambiar de tarea sin cerrar ciclos genera **residuo de atención** (hasta 40 % de pérdida productiva), mitigado por notas *ready-to-resume*.
- **[Evidencia académica] Falacia de rachas binarias:** *Lally et al. (2010)* probaron que omitir un día aislado no tiene efecto negativo medible en la formación de hábitos. Las rachas binarias que caen a cero disparan el **Efecto de Violación de la Abstinencia** (*Abstinence Violation Effect*). El *Lived Informatics Model* (*Epstein et al., 2015, 2016*, $N = 193$) confirma que el abandono se acelera por sobrecarga de mantenimiento y culpa inducida por rachas rotas.
- **[Industria / Diseño de juegos] *Rested XP*, topes suaves y metas flexibles:**
  - **Rested XP (*World of Warcraft*):** Reencuadrar matemáticamente la fatiga (-50 % XP) como tasa base (100 %) + bono de descanso offline (**200 % *Rested XP***) convirtió el rechazo en percepción positiva.
  - **Consistencia flexible:** Aunque los *Streak Freezes* redujeron *churn* un 21 % en *Duolingo*, siguen anclados a la aversión a la pérdida; como alternativa ética sin rachas se proponen **metas semanales flexibles** (p. ej. 4 días/semana), **ventanas móviles de consistencia** (p. ej. "13 de los últimos 14 días") y **mapas de calor**.
- **[Evidencia académica] + [Industria] Prevención del *Novelty Decay* tras el primer mes:** Tras las fases de Luna de miel (Días 1–14) y Cambio extrínseco (Días 15–45), la retención individual se sostiene mediante: (1) **Desvanecimiento gradual de recompensas** (*reward-fading*, OIT) hacia visualizaciones analíticas de maestría propia; (2) **Empoderamiento de Creatividad y Feedback (*Core Drive 3*)**; (3) **Variabilidad controlada (*Core Drive 7*)**; y (4) sinergias futuras con experimentos temporales personales (HU independiente del Laboratorio).

#### Matices, contradicciones y huecos de evidencia
- **Contradicción:** El reporte *Architectural Framework for Cognitive Ergonomics* propone bloquear el registro a las 4.5 h y penalizar el *Rested Pool* al día siguiente — **incompatible con la Honestidad Protegida** de Heurix (el espejo analítico nunca bloquea ni castiga).
- **Hueco de evidencia:** No existen ensayos longitudinales (> 3 meses) en el cuaderno que validen *Rested XP* en software de productividad/estudio ni sobre *novelty decay* en apps 100 % offline de un solo usuario.

---

### Eje D — Eventos y temporadas para un solo usuario (*Solo Live-Ops*, `v2.1+`) *(Pregunta 8)*

#### Hallazgos clave
- **[Industria / Diseño de juegos] Pases sin expiración (*Deep Rock Galactic*):** Pases de temporada 100 % gratuitos que **nunca expiran**, permiten elegir qué temporada pasada progresar en cualquier momento y trasladan cosméticos estacionales perdidos a *loot pools* permanentes (*Cargo Crates*, *Lost Packs*).
- **[Industria / Diseño de juegos] Ventanas de gracia (*Finch*):** Eventos mensuales de 30 días sin castigo tras ausencias de semanas, con **ventana de gracia de 14 días** post-evento antes de pasar los ítems a la tienda permanente.
- **[Industria / Diseño de juegos] Generación procedural offline por semilla de fecha (*Slay the Spire*):** Retos deterministas generados en el cliente mediante semillas PRNG derivadas de la fecha local (*date-derived PRNG seeds*), 100 % offline y sin servidores.
- **[Industria / Diseño de juegos] Reenganche suave tras ausencias (> 7 días):** Suprimir listas atrasadas abrumadoras y escalar temporalmente las metas al 50–80 % durante las primeras 3 sesiones de regreso.
- **[Comunidad / Foros] Recepción y riesgos:** En *Overwatch Forums* y *r/Games* valoran eliminar el FOMO; en *Steam Discussions* de *Deep Rock Galactic* critican pases excesivamente lentos (~100 h) o misiones rígidas ajenas a sus objetivos reales. En *Cozy Grove* (*r/CozyGamers*), los bloqueos rígidos de 24 h frustran a usuarios con horarios irregulares.

#### Huecos de evidencia
- No existe evidencia académica empírica en el cuaderno sobre *Solo Live-Ops* offline en aplicaciones de productividad o estudio; el respaldo proviene de videojuegos de referencia y diseño de sistemas.

---

## 4. Auditoría Crítica contra `GUIA_DESARROLLO_V2.md`

### 4.1 Matiz de las 4 monedas: patrón oscuro vs. carga cognitiva
- **Patrón oscuro (*Intermediate Currency*):** En *Clash Royale* y *Duolingo* (*Gray et al., 2018*), la manipulación ocurre al entrelazar divisas con **tasas de conversión opacas** que ocultan el valor real.
- **4 monedas transparentes sin conversión:** Si *Monedas generales*, *Esencia de Estudio*, *Esencia de Trabajo* y *Gemas raras* tienen origen y uso explícitos y **cero conversiones ocultas**, **no son un patrón oscuro**.
- **Trade-off real:** Cada divisa adicional añade carga extraña (*Sweller, 1988*) y exige equilibrar sus propias fuentes y sumideros (*sources & sinks*, *LiveOps Strategy, 2026*). **Solución arquitectónica:** construir la BD con billetera extensible (`wallet_balances` + `currency_ledger`) para decidir con libertad si la UI del MVP arranca con **2 divisas** (`Monedas` + `Gemas`) o con **4 divisas** (`Monedas`, `Esencia de Estudio`, `Esencia de Trabajo`, `Gemas`) sin requerir migraciones futuras.

### 4.2 Anti-farming sin romper `< 15 s`
- **Falla detectada en `GUIA_DESARROLLO_V2.md`:** Otorgar `10` monedas por bloque cerrado de 25 min y `max(1, duration_minutes // 25)` cofres premia sesiones cortas (< 25 min) e incentiva partir bloques de 45–50 min en dos sesiones cortas.
- **Solución sin fricción (`0 s` extra en formulario):** Calcular la recompensa sobre el **acumulado diario continuo de minutos efectivos** ($M_{\text{día}}$) con tasa lineal hasta ~4.0 h ($240\text{ min}$) y amortiguamiento suave posterior:
  $$\Phi(H_{\text{daily}}) = \frac{1}{1 + 0.5\,(H_{\text{daily}} - 4.0)} \quad \text{para } H_{\text{daily}} > 4.0\text{ h}$$
  Partir 50 min en 2×25 min aporta exactamente los mismos 50 minutos al acumulado diario, eliminando toda ventaja de fraccionamiento.
- **Descartado de los reportes de síntesis:** Monitoreo del SO (*Screen Time / UsageStats*), *micro-check-ins* cada 5 min o resúmenes obligatorios de 30–60 s (violan `< 15 s` o la filosofía no invasiva).

### 4.3 Riesgos conductuales: Ley de Goodhart y Sobrejustificación
- **Ley de Goodhart (*Goodhart, 1984*; *Hanus & Fox, 2015*; *Forsgren et al., 2021*):** En Estudio, optimizar XP fomenta repasar lo fácil (*XP farming*); se mitiga separando `mastery_xp` (con anti-*cramming*) de `avatar_xp`. En Trabajo, premiar solo volumen induce sobretrabajo y castigar IA induce ocultamiento (*Shadow AI*, 57 % en *Worklytics*).
- **Efecto de Sobrejustificación (*Lepper et al., 1973*; *Deci et al., 1999* [128 estudios]; *Mekler et al., 2017*; *Diefenbach & Müssig, 2019*; *Jedel & Palmquist, 2026*):** Las recompensas controladoras erosionan la motivación intrínseca; las percibidas con **significado informacional** apoyan la competencia y protegen la autonomía (incluyendo un modo minimalista opcional / *off-ramp*).

### 4.4 Tabla de Decisiones (Auditoría Cruzada)

| Elemento evaluado | Decisión | Justificación basada en fuentes | Tipo de fuente |
| :--- | :--- | :--- | :--- |
| **Economía de 4 monedas** (*Monedas, Esencia Estudio, Esencia Trabajo, Gemas*) | **Ajustar / Decidir en diseño** *(BD extensible para N divisas; evaluar 2 vs. 4 visibles en MVP según sumideros reales)* | Sin conversiones opacas no es patrón oscuro, pero *Sweller (1988)* pide minimizar carga extraña y *LiveOps Strategy (2026)* exige *sources & sinks* equilibrados por divisa. | **Primaria académica** (*Sweller, 1988*), **Primaria industria** (*Clash Royale*, *LiveOps Strategy*), **Reporte de síntesis** |
| **Recompensa por bloque cerrado (`10` monedas / `max(1, min//25)` cofres)** | **Ajustar** *(migrar a minutos continuos acumulados en el día con decaimiento suave tras ~4 h)* | Elimina *farming* por división de bloques y alinea el tope con la fatiga prefrontal (*Ericsson et al., 1993*; *Wiehler et al., 2022*) con `0 s` de fricción. | **Primaria académica** (*Ericsson, 1993*; *Wiehler, 2022*), **Reportes de síntesis** |
| **Candado Anti-Trampa** (no penalizar `"Me atoré"`, `forgot` ni IA Nivel 3) | **Conservar** | Evita *Shadow AI* (57 %), culpa/regulación introyectada (*Ryan & Deci, 2000*) y protege la honestidad del espejo analítico. | **Primaria académica** (*Ryan & Deci, 2000*), **Primaria industria** (*Worklytics*), **Docs del proyecto** |
| **Cofres Gacha** (cosméticos, offline, sin dinero real) | **Posponer a `v2.1+`** *(MVP `v2.0` 100 % determinista)* | *5 Ethical Gamification Principles (2026)* prioriza recompensas deterministas; *Sailer et al. (2017)* respaldan personalización sobria sin arte complejo en MVP. | **Primaria académica** (*Sailer, 2017*), **Primaria industria**, **Reporte de síntesis** |
| **Pity System en 10** (Épico+ garantizado en cofre #11) | **Conservar** *(para `v2.1+`)* | *Thavamuni et al. (2025)* sitúan el umbral de riesgo compulsivo en $N \approx 55$ intentos; un *pity* de 10–20 es seguro y transparente. | **Primaria académica** (*Thavamuni, 2025*), **Primaria industria** (*Genshin Impact*), **Reporte de síntesis** |
| **Tope diario ~4 h (y tope suave de monedas/cofres)** | **Conservar** *(sin bloqueo duro del cronómetro)* | Coincide con el techo de práctica deliberada (*Ericsson, 1993*) y evita fatiga prefrontal (*Wiehler, 2022*), manteniendo el registro analítico real intacto. | **Primaria académica** (*Ericsson, 1993*; *Wiehler, 2022*), **Reporte de síntesis** |
| **Variantes *Shiny* (3 %–18 % máx.)** | **Posponer a `v2.1+`** | *Balatro* y *Pokémon* validan variantes como meta *endgame* cosmética; requiere ítems/arte propios para lucir bien. | **Primaria industria** (*Balatro*, *Pokémon GO*), **Reporte de síntesis** |
| **Reembolso de duplicados en monedas ($\times 2$ si es *Shiny*)** | **Ajustar** *(añadir protección histórica de duplicados antes del reembolso en `v2.1+`)* | *Hearthstone* y *r/hearthstone* muestran que el *dusting* sin protección histórica frustra antes de completar el set. | **Primaria industria** (*Hearthstone*), **Foro** (*r/hearthstone*, *r/gamedesign*), **Reporte de síntesis** |
| **Los 5 logros actuales de `GUIA_DESARROLLO_V2.md`** | **Ajustar** *(conservar en Estudio y añadir logros equivalentes para Trabajo)* | *Jedel & Palmquist (2026)* y *Mayrhofer et al. (2026)* validan logros informacionales de maestría; los 5 actuales ignoran el modo Trabajo. | **Primaria académica** (*Jedel & Palmquist, 2026*; *Mayrhofer, 2026*), **Primaria industria** (*Chou*), **Docs del proyecto** |

---

## 5. Borrador de Diseño por Fases (`v2.0` MVP vs. `v2.1+`)

### 5.1 Fase MVP `v2.0` (determinista, 100 % offline y sin arte custom)
- **Economía continua anti-farming (`app/gamification.py`):**
  - **[Propuesta de diseño para Heurix]** Entre `0–240 min` acumulados en el día ($4.0\text{ h}$): `0.4` monedas/min (`~10` monedas cada 25 min, `~96` monedas base en 4 h). Por encima de `240 min/día`: amortiguamiento suave $\Phi(H_{\text{daily}}) = \frac{1}{1 + 0.5(H_{\text{daily}} - 4.0)}$. El Espejo Analítico registra siempre el 100 % del tiempo real sin bloqueos.
  - **Candado Anti-Trampa:** `gamification.py` no recibe `ai_delegation_level`, `perceived_effort` ni `delayed_recall_check == "forgot"` como penalizadores.
- **Progresión RPG dual y catálogo MVP:**
  - `avatar_xp_earned` compartido entre Estudio y Trabajo sobre la curva $100 \times L^{1.45}$; `mastery_xp_earned` exclusivo de Estudio (sin contaminar DSR).
  - **Temas de UI** aprovechando los tokens CSS `:root` sin `!important` (`HU-014`), **emojis sobrios** y **Títulos equipables** en el header.
  - **Logros duales con hitos raros:** Conservar los 5 logros de Estudio (*Arquitecto de Esquemas, Puente Conceptual, Mente en Papel, Rescatista del Olvido, Fracaso Productivo*) y sumar equivalentes de Trabajo (p. ej. *Flujo Ininterrumpido*, *Código Auditado*, *Energía Sostenible*).
  - **Anti-*novelty decay*:** *Reward-fading* hacia *insights* propios del Dashboard y sinergia futura con la HU independiente del Laboratorio Experimental.
- **Ritmo anti-burnout (sin rachas punitivas):**
  - **Consistencia en ventana móvil + meta semanal flexible** (`weekly_days_goal`, default `4` días/semana + ventana de 14 días + mapa de calor).
  - **Bono positivo *Rested XP* (opcional, sin deuda):** tras descanso offline saludable, los primeros 60–120 min reciben un bono positivo (`1.5×`–`2.0×` en `avatar_xp`), **sin** bloqueo duro a las 4.5 h ni penalizaciones al día siguiente.
- **Extensibilidad en PostgreSQL 16 + Alembic (`0005_gamification_mvp`):**
  - Tablas núcleo (`subjects`, `topics`, `study_sessions`, `session_applied_topics`, `tags`, `session_tags`) **intactas**.
  - Nuevas capas desacopladas: `app/gamification.py` (lógica pura) + `app/services/gamification_service.py` + `data/gamification_catalog.json` (sembrado idempotente).
  - Tablas aditivas sugeridas: `user_profile` (`id = 1`, `active_title`, `active_ui_theme`, `weekly_days_goal`, `pity_counter`), `wallet_balances` / `currency_ledger` (extensible a 2 o 4+ monedas sin nuevas migraciones), `cosmetic_items` (`category` extensible: `ui_theme | title | emoji_badge`, y en `v2.1+` `chart_palette | pomodoro_sound | hat | outfit | desk_pet`), `user_inventory` (`is_shiny DEFAULT false`), `achievements` y `user_achievements`.

### 5.2 Fase `v2.1+` (coleccionismo, gacha ético y *Solo Live-Ops*)
- **Gacha ético 100 % cosmético y offline:** *hard pity* corto (`10`, con *soft pity* opcional en `7–8`), **protección histórica de duplicados** dentro de cada rareza antes de convertir repetidos en monedas automáticamente, y variantes *Shiny / Lúcidas* (`3 %–18 %`, reembolso $\times 2$) cuando exista arte propio (avatares SVG modulares, acompañantes, etc.).
- **Solo Live-Ops 100 % offline (dos formatos sin FOMO):**
  1. **Temporadas / Archivos Temáticos Sin Expiración** *(estilo Deep Rock Galactic + Finch)*: colecciones en JSON activables a voluntad que nunca caducan, con ventana de gracia y acceso permanente en tienda/archivo.
  2. **Contratos Semanales Voluntarios con Semilla Local por Fecha** *(estilo Slay the Spire)*: 1–2 retos semanales generados offline mediante PRNG con la fecha ISO local, 100 % ignorables sin castigo y con reenganche suave (`50–80 %` de meta durante 3 sesiones) si `days_since_last_session > 7`.

---

## 6. Decisiones concretas cerradas para implementar `HU-010` (`v2.0.0` MVP)

Las **5 decisiones de producto** quedaron cerradas e implementadas en `v2.0.0`:

1. **Divisas visibles en el MVP (`2` visibles sobre BD extensible a $N$):** UI con `🪙 Monedas` + `💎 Gemas` (`wallet_balances` + `currency_ledger`); `study_essence` y `work_essence` quedan documentadas para `v2.1+` sin migraciones.
2. **Concepto e identidad visual:** 4.ª pestaña **`Perfil`** (Ficha RPG dual con ramas Estudio/Trabajo + Ritmo 14d/28d, Logros, Tienda/Inventario unificados con vista previa de temas y ledger), identidad compacta + píldora `🪙 · 💎` en el header, e interruptor **`Modo Sobrio` (*off-ramp*)**.
3. **Catálogo inicial (`data/gamification_catalog.json`):** 6 Temas UI (`tokyo_night`, `nord_frost`, `gruvbox_amber`, `catppuccin_mocha`, `paper_daylight` claro, `obsidian_emerald`), 10 Emblemas emoji, 19 Títulos y 12 Logros duales (5 Estudio + 5 Trabajo + 2 Hitos Raros) indexados por `code` estable para futura curación narrativa sin migraciones.
4. **Calibración económica:** `0.4 🪙/min` hasta `240 min/día` (`96 🪙`) + integral logarítmica suave tras 4 h (`6 h = 129 🪙`, `8 h = 149 🪙`), temas `🪙` en `300–450`, `💎` en logros (`15`/`30`) + meta semanal (`5 💎`) + múltiplos de nivel 5 (`10 💎`). *Rested XP* pospuesto a `v2.0.1`.
5. **Integración con recálculo (`recalculation.py`) e historial previo:** modelo híbrido — monedas ajustadas por día en `currency_ledger` con piso `0` (sin deuda ni revocación de compras), logros/títulos/`💎` permanentes e idempotentes, y backfill automático único del historial `v1.2.0`.

---

## 7. Banco Maestro de Referencias

### BLOQUE 1 — FUENTES PRIMARIAS

#### A. Psicología motivacional, SDT, CET y ética del auto-seguimiento
- **Brühlmann, F. (2013).** *Gamification From the Perspective of Self-Determination Theory and Flow.* Bachelor Thesis, Institute of Psychology, University of Basel. `[Académica]`
- **Brühlmann, F. (2016).** *The Effects of Framing in Gamification: A Study of Failure.* `[Académica]`
- **Chou, Y.-K. (2014–2016).** *Actionable Gamification: Beyond Points, Badges, and Leaderboards* (Marco Octalysis: *White Hat* vs. *Black Hat Gamification*). `[Libro / Marco teórico]`
- **Deci, E. L. (1975).** *Intrinsic motivation.* Plenum Press. `[Libro / Marco teórico]`
- **Deci, E. L., & Ryan, R. M. (1985).** *Intrinsic motivation and self-determination in human behavior.* Plenum Press / Springer. `[Libro / Marco teórico]`
- **Deci, E. L., Koestner, R., & Ryan, R. M. (1999).** *A meta-analytic review of experiments examining the effects of extrinsic rewards on intrinsic motivation.* Psychological Bulletin, 125(6), 627–668. `[Académica]`
- **Deci, E. L., Koestner, R., & Ryan, R. M. (2001).** *Extrinsic rewards and intrinsic motivation in education: Reconsidered once again.* Review of Educational Research, 71(1), 1–27. `[Académica]`
- **Deterding, S., Dixon, D., Khaled, R., & Nacke, L. (2011).** *From game design elements to gamefulness: Defining "gamification".* Proceedings of the 15th International Academic MindTrek Conference, ACM, pp. 9–15. `[Académica]`
- **Diefenbach, S., & Müssig, A. (2019).** *Counterproductive effects of gamification: An analysis on the example of the gamified task manager Habitica.* International Journal of Human-Computer Studies, 190–210. `[Académica]`
- **Dymke, A. (2023).** *A dual lens on self-tracking: exploring general ethics and feminist concerns.* Bachelorarbeit, HAW Hamburg. `[Académica]`
- **Gray, C. M., et al. (2018).** *The Dark (Patterns) Side of UX Design.* Proceedings of the 2018 CHI Conference on Human Factors in Computing Systems (CHI '18), ACM, pp. 1–14. `[Académica]`
- **Hamari, J. (2017).** *Do badges increase user activity? A field experiment on the effects of gamification.* Computers in Human Behavior, 71, 469–478. `[Académica]`
- **Hamari, J., Koivisto, J., & Sarsa, H. (2014).** *Does Gamification Work? – A Literature Review of Empirical Studies on Gamification.* Proceedings of the 47th Hawaii International Conference on System Sciences (HICSS), IEEE, pp. 3025–3034. `[Académica]`
- **Hanus, M. D., & Fox, J. (2015).** *Assessing the effects of gamification in the classroom: A longitudinal study on intrinsic motivation, social comparison, satisfaction, effort, and academic performance.* Computers & Education, 80, 152–161. `[Académica]`
- **Huyen, N. T. T. (2020).** *Cognitive Evaluation Theory: What nurtures our intrinsic motivation?* Preprint OSF / ResearchGate. `[Académica]`
- **Jedel, I., & Palmquist, A. (2026).** *To reward or not reward: how the interpretation of virtual rewards affects intrinsic motivation in gamified learning.* Proceedings of the 2026 CHI Conference on Human Factors in Computing Systems (CHI '26), ACM. `[Académica]`
- **Lepper, M. R., Greene, D., & Nisbett, R. E. (1973).** *Experimento del certificado "Good Player" sobre el efecto de sobrejustificación.* `[Académica]`
- **Lupton, D. (2014).** *Self-Tracking Modes: Reflexive Self-Monitoring and Data Practices.* SSRN Electronic Journal. `[Académica]`
- **Lupton, D. (2016).** *Quantified Self.* Polity Press. `[Libro / Marco teórico]`
- **Mayrhofer, J., Ameseder, R., Feichtner, R., et al. (2026).** *Trophies, Achievements, and Badges: Explaining Differences in Gamification Motivation using Self-Determination Theory and Hexad Player-Type.* Computers in Human Behavior Reports. `[Académica]`
- **Mekler, E. D., Brühlmann, F., Tuch, A. N., & Opwis, K. (2017).** *Towards understanding the effects of individual gamification elements on intrinsic motivation and performance.* Computers in Human Behavior, 71, 525–534. `[Académica]`
- **Meyer, A., Fritz, T., Murphy, G. C., & Zimmermann, T. (s. f.).** *Design Recommendations for Self-Monitoring in the Workplace: Studies in Software Development.* University of Zurich / UBC / Microsoft Research. `[Académica]`
- **Peters, D., & Calvo, R. (2022).** *Research-Based Guidelines for Supporting Psychological Wellbeing in User Experience* (`selfdeterminationtheory.org`). `[Académica]`
- **Ryan, R. M., & Deci, E. L. (2000a).** *Intrinsic and extrinsic motivations: Classic definitions and new directions.* Contemporary Educational Psychology, 25(1), 54–67. `[Académica]`
- **Ryan, R. M., & Deci, E. L. (2000b).** *Self-determination theory and the facilitation of intrinsic motivation, social development, and well-being.* American Psychologist, 55(1), 68–78. `[Académica]`
- **Ryan, R. M., & Deci, E. L. (2017).** *Self-Determination Theory: Basic Psychological Needs in Motivation, Development, and Wellness.* The Guilford Press. `[Libro / Marco teórico]`
- **Ryan, R. M., & Deci, E. L. (2020).** *Intrinsic and extrinsic motivation from a self-determination theory perspective: Definitions, theory, practices, and future directions.* Contemporary Educational Psychology, 61, 101860. `[Académica]`
- **Sailer, M., Hense, J. U., Mayr, S. K., & Mandl, H. (2017).** *How gamification motivates: An experimental study of the effects of specific game design elements on psychological need satisfaction.* Computers in Human Behavior, 69, 371–380. `[Académica]`
- **Van Dijk, E., Beute, F., Westerink, J., & Ijsselstejn, W. A. (2015).** *Unintended Effects of Self-Tracking.* CHI'15 Workshop on 'Beyond Personal Informatics: Designing for Experiences of Data'. `[Académica]`
- **Wieczorek, M., O’Brolchain, F., Saghai, Y., & Gordijn, B. (2022).** *The ethics of self-tracking. A comprehensive review of the literature.* Ethics & Behavior (Taylor & Francis). `[Académica]`
- **Gamification Hub (2026).** *5 Ethical Gamification Principles for Human-Centric Design.* `[Industria / Diseño]`
- **Liberty, S. (s. f.).** *Ethical Gamification: Designing for User Well-being in the Age of Addictive Tech.* Prototypr. `[Industria / Diseño]`

#### B. Gacha, probabilidad ética, *pity systems* y refuerzo variable
- **Chen, C., & Fang, Z. (2023).** *Gacha Game Analysis and Design.* Proceedings of the ACM on Measurement and Analysis of Computing Systems, 7(1), 6:1–6:45. `[Académica]`
- **Ferster, C. B., & Skinner, B. F. (1957).** *Schedules of Reinforcement.* Appleton-Century-Crofts. `[Libro / Marco teórico]`
- **Tang, A. C. Y., Lee, P. H., Lam, S. C., Siu, S. C. N., Ye, C. J., & Lee, R. L.-T. (2022).** *Prediction of problem gambling by demographics, gaming behavior and psychological correlates among gacha gamers: A cross-sectional online survey in Chinese young adults.* Frontiers in Psychiatry, 13, 940281. `[Académica]`
- **Thavamuni, S., Khalid, M. N. A., & Iida, H. (2025).** *Inherent Addiction Mechanisms in Video Games' Gacha.* MDPI Information, 16(10), 890. `[Académica]`
- **Xiao, L. Y., Henderson, L. L., Nielsen, R. K. L., & Newall, P. W. S. (2022).** *Regulating Gambling-Like Video Game Loot Boxes: a Public Health Framework Comparing Industry Self-Regulation, Existing National Legal Approaches, and Other Potential Approaches.* Current Addiction Reports, 9(3), 163–178. `[Académica]`
- **HoYoverse (2020).** *Genshin Impact* (Sistema *Wish*, tasas base 0.6 %, *soft pity*, *hard pity* 90/80, garantía 50/50). `[Industria / Diseño]`
- **Machinations (s. f.).** *Gacha, Loot and Reward System Models You Can Play* (incluyendo *Gacha Pack Progression Economy* de C. Zhang). `[Industria / Diseño]`
- **Supercell (s. f.).** *ALL ABOUT DROP RATES! × Clash Royale* (economía multimoneda y tasas de caída). `[Industria / Diseño]`
- **Wikipedia (s. f.).** *Gacha game* (taxonomía de *soft pity*, *hard pity*, *sparking* y *open/closed gacha*). `[Industria / Diseño]`
- **r/gamedesign (s. f.).** *How do I design a gacha mechanic in a non-predatory manner?* Reddit. `[Foro / Comunidad]`
- **r/gamedev (s. f.).** *Gamedev question, how is the following system called want to research it* (*bad luck mitigation / pity drops*). Reddit. `[Foro / Comunidad]`

#### C. Coleccionismo, compendios y economías de duplicados
- **Blizzard Entertainment (s. f.).** *Hearthstone* (economía *Arcane Dust* 4:1 y protección histórica de duplicados). `[Industria / Diseño]`
- **Blizzard Forums & r/hearthstone (s. f.).** *Packs are giving me commons I already have 2 of* y *Cataloguing the issues/confusions with Caverns of Time duplicate protection.* `[Foro / Comunidad]`
- **LocalThunk / Balatro (s. f.).** *Balatro* (compendio de 150 Jokers y variantes *Foil*, *Holographic*, *Polychrome*, *Negative*). `[Industria / Diseño]`
- **Nintendo (s. f.).** *Animal Crossing: New Horizons* (museo/compendio de completismo). `[Industria / Diseño]`
- **Niantic / Pokémon (s. f.).** *Pokémon GO* (variantes *Shiny* y monetización por FOMO, analizado en *r/TheSilphRoad*). `[Foro / Comunidad]`

#### D. Casos de estudio de apps gamificadas, retención y abandono
- **Epstein, D. A., Ping, A., Fogarty, J., & Munson, S. A. (2015).** *A lived informatics model of personal informatics.* UbiComp / ACM. `[Académica]`
- **Epstein, D. A., Caraway, M., Johnston, C., Ping, A., Fogarty, J., & Munson, S. A. (2016).** *Beyond abandonment to next steps: Understanding and designing for life after personal informatics tool use.* CHI / ACM. `[Académica]`
- **Espinosa Ospina, L. (2026).** *Gamification Motivation and Contradiction: A critical analysis of Duolingo.* TH Köln – University of Applied Sciences (ResearchGate). `[Académica]`
- **Kahneman, D., & Tversky, A. (1979).** *Prospect theory: An analysis of decision under risk.* Econometrica, 47(2), 263–291. `[Académica]`
- **Lally, P., van Jaarsveld, C. H. M., Potts, H. W. W., & Wardle, J. (2010).** *How are habits formed: Modelling habit formation in the real world.* European Journal of Social Psychology, 40(6), 998–1009. `[Académica]`
- **Nunes, J. C., & Dreze, X. (2006).** *The endowed progress effect: How artificial advancement increases effort.* Journal of Consumer Research, 32(4), 504–512. `[Académica]`
- **Duolingo (s. f. / 2026).** *Duolingo* (*Streaks*, *Streak Freezes*, *Weekend Amulets*, ligas semanales). `[Industria / Diseño]`
- **Finch Care (s. f.).** *Finch: Self Care Pet* (acompañante no punitivo, eventos de 30 días, ventana de gracia de 14 días). `[Industria / Diseño]`
- **Forest & Shikudo (s. f.).** *Forest* y *Focus Plant: Pomodoro Forest*. `[Industria / Diseño]`
- **HabitRPG / Habitica (s. f.).** *Habitica* (RPG de tareas, pérdida de HP y daño al grupo). `[Industria / Diseño]`
- **Streaks & Happier (s. f.).** *Streaks* (metas semanales flexibles) y *Happier*, analizados en *Professor Game (Ep. 423)*. `[Industria / Diseño]`
- **r/getdisciplined (s. f.).** *I stopped tracking streaks and started tracking consistency windows — completely changed how I stick to goals.* Reddit. `[Foro / Comunidad]`

#### E. Ritmo anti-burnout, neurobiología de la fatiga, *Rested XP*, Ley de Goodhart y *Solo Live-Ops*
- **Ericsson, K. A., Krampe, R. T., & Tesch-Römer, C. (1993).** *The role of deliberate practice in the acquisition of expert performance.* Psychological Review. `[Académica]`
- **Goodhart, C. (1975 / 1984).** *Ley de Goodhart* (*"When a measure becomes a target, it ceases to be a good measure"*). `[Libro / Marco teórico]`
- **Leroy, S. (2009).** *Why is it so hard to do my work? The challenge of attention residue when switching between work tasks.* Organizational Behavior and Human Decision Processes, 109(2), 168–181. `[Académica]`
- **Leroy, S., & Glomb, T. (2018).** *Tasks Interrupted: How Anticipating Time Pressure on Resumption of an Interrupted Task Causes Attention Residue and Low Performance on Interrupting Tasks and How a “Ready-to-Resume” Plan Mitigates the Effects.* Organization Science. `[Académica]`
- **Rubinstein, J. S., Meyer, D. E., & Evans, J. E. (2001).** *Executive control of cognitive processes in task switching.* Journal of Experimental Psychology: Human Perception and Performance. `[Académica]`
- **Tononi, G., & Cirelli, C. (2004).** *Sleep and synaptic homeostasis: a hypothesis.* Brain Research Bulletin, 62(2), 143–150. `[Académica]`
- **Tononi, G., & Cirelli, C. (2014).** *Sleep and the price of plasticity: from synaptic and cellular homeostasis to memory consolidation and integration.* Neuron, 81(1), 12–34. `[Académica]`
- **Tononi, G., & Cirelli, C. (2022).** *The why and how of sleep-dependent synaptic down-selection.* Seminars in Cell & Developmental Biology (PMC8426406). `[Académica]`
- **Wiehler, A., Branzoli, F., Adanyeguh, I., Mochel, F., & Pessiglione, M. (2022).** *A neuro-metabolic account of why daylong cognitive work alters the control of economic decisions.* Current Biology. `[Académica]`
- **Blizzard Entertainment (s. f.).** *World of Warcraft* (reencuadre positivo de fatiga a bono de 200 % *Rested XP*). `[Industria / Diseño]`
- **Ghost Ship Games (s. f.).** *Deep Rock Galactic* (*Performance Passes* sin expiración y reactivación de temporadas). `[Industria / Diseño]`
- **Mega Crit (s. f.).** *Slay the Spire* (*Daily Climb* mediante semillas deterministas por fecha). `[Industria / Diseño]`
- **Spry Fox (s. f.).** *Cozy Grove* (bloqueo temporal de 24 h). `[Industria / Diseño]`
- **LiveOps Strategy for Games (2026) / Heroic Labs / Deconstructor of Fun.** *Guías de diseño de LiveOps, Battle Passes y balance de fuentes/sumideros (sources & sinks).* `[Industria / Diseño]`
- **Overwatch Forums (s. f.).** *BattlePasses that don't expire.* `[Foro / Comunidad]`

---

### BLOQUE 2 — REPORTES DE SÍNTESIS DEL CUADERNO

> **Nota metodológica:** Los siguientes 5 documentos son **reportes técnicos de síntesis** generados para estructurar patrones de diseño e ingeniería a partir de la literatura primaria y de industria. **No son fuentes primarias ni estudios empíricos originales.**

1. **`Architectural Design of Ethical Gacha Mechanics and Variable Reinforcement for Personal Productivity Systems`** — Motores probabilísticos de *gacha* y *pity systems* adaptados a recompensas cosméticas offline bajo SDT/CET, tope diario suave y transparencia económica.
2. **`Architectural Framework for Cognitive Ergonomics: Translating Game Economy Pacing to Sustainable Deep Work Systems`** — Neurobiología de la fatiga (~3.5–4 h de práctica deliberada, homeostasis sináptica, residuo de atención) integrada con ritmo tipo *Rested XP*, cuotas flexibles y mitigación de la Ley de Goodhart.
3. **`Architecture of Asynchronous Live-Operations: Designing Non-Punitive Engagement Loops in Single-Player Games and Solo Productivity Software`** — Patrones de *Solo Live-Ops* 100 % offline (pases sin expiración, semillas PRNG por fecha local, ventanas de gracia y reenganche suave tras ausencias).
4. **`Structural Architecture of Digital Collection Systems: Game Design, Behavioral Psychology, and Product Applications`** — Compendios, protección histórica contra duplicados, reciclaje automático y variantes raras/*Shiny* para herramientas minimalistas.
5. **`Comparative Architectural Analysis of Gamified Productivity, Habit-Tracking, and Digital Study Systems`** — Comparativa de arquetipos reales (*Habitica, Forest, Focus Plant, Finch, Duolingo, PKMs*) frente a fallos de rachas binarias, *novelty decay* y ventanas móviles de consistencia.
