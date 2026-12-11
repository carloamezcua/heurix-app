# Contexto de Investigación — Trabajo Intelectual, Energía, Etiquetas e IA (Fase 0)

**Estado:** Cerrado — Investigación y decisiones de diseño `v1.1` aprobadas (`HU-002`)  
**Fecha de inicio:** 2026-12-10 · **Última actualización:** 2026-12-10  
**Producto:** **Heurix (`HX`)** *(ver `docs/DECISION_REBRANDING.md`)*  
**Complementa a:** `docs/CONTEXTO_FUENTES.md` *(enfoque de ciencia cognitiva del estudio)*

---

## 1. Propósito de este documento

Antes de diseñar nuevas tablas, migraciones con Alembic, etiquetas o reglas de gamificación para `v1.1`, este documento busca replicar el rigor de `docs/CONTEXTO_FUENTES.md` aplicado al **trabajo intelectual y desarrollo de proyectos**:

1. Formular las **preguntas reales** que queremos que nuestros propios datos respondan.
2. Revisar **evidencia científica y marcos prácticos** sobre foco, energía, fragmentación, etiquetado ligero y uso de IA/agentes en desarrollo.
3. Derivar un **modelo mínimo de captura** (baja fricción diaria, `< 15` segundos por sesión) y un conjunto de **visualizaciones e indicadores honestos** que no distorsionen las métricas de estudio.

> **Principio rector:** Ningún campo entra al formulario ni a PostgreSQL si no responde al menos una pregunta concreta de la Sección 2.

---

## 2. Preguntas semilla que queremos responder con nuestros datos

### A. Tiempo, foco y ritmo circadiano
- ¿En qué franjas del día produzco trabajo profundo sostenido frente a trabajo fragmentado o superficial?
- ¿Cuántas horas de trabajo cognitivo exigente aguanto realmente al día antes de que caiga mi calidad o aumenten los bloqueos?
- ¿Cuánto tiempo real pierdo por interrupciones y cambios de contexto entre tareas o proyectos?

### B. Energía y carga subjetiva
- ¿Qué tipos de tareas o proyectos me drenan la energía y cuáles me mantienen en flujo?
- ¿Conviene registrar solo energía inicial o también el cambio de energía al cerrar la sesión (drenaje vs. recarga)?
- ¿Cómo se relacionan mi nivel de energía y mi franja horaria con la sensación de avance (`Fluida`, `Retadora`, `Pesada`, `Me atoré`)?

### C. Etiquetas y taxonomía de baja fricción
- ¿Qué nivel de detalle en etiquetas permite descubrir patrones útiles sin provocar "fatiga de categorización" (demasiadas etiquetas huérfanas o inconsistentes)?
- ¿Conviene usar etiquetas libres con autocompletado, categorías fijas (p. ej. `deep-work`, `bugfix`, `reunion`, `planeacion`, `docs`), o un modelo híbrido?
- ¿Deben las etiquetas aplicarse solo a Trabajo o ser transversales a Estudio y Trabajo?

### D. Uso de IA y agentes en desarrollo: productividad vs. deuda técnica/de comprensión
- En **estudio**, delegar de más genera *deuda cognitiva* (no se consolida la memoria). En **desarrollo/trabajo**, usar agentes de IA puede multiplicar la entrega, pero introduce otros riesgos: *deuda técnica*, *código opaco* y *deuda de comprensión* (no entender el sistema que construiste).
- ¿Qué dimensiones distinguen un uso **productivo y consciente** de IA en proyectos (p. ej. arquitectura clara, pruebas, revisión activa, aprendizaje progresivo) frente a un uso **opaco o riesgoso** (aceptar cambios sin comprender ni verificar)?
- ¿Cómo debería comportarse la **gamificación / XP** en modo Trabajo para no castigar el uso inteligente de agentes ni premiar horas vacías o sobretrabajo?

---

## 3. Síntesis de evidencia por eje de investigación

> **Nota metodológica:** Se distinguen explícitamente los **estudios académicos / ensayos controlados** de los **estudios de industria / literatura gris** (p. ej. GitClear, Apiiro, Sonar, DeskTime), y se documentan los **huecos de evidencia** donde no existe respaldo empírico directo en las fuentes revisadas.

### 3.1 Trabajo profundo vs. fragmentación y costo de interrupciones en programación

**Hallazgos empíricos clave**
- **Cadena de distracción y costo de recuperación:** En estudios de campo con trabajadores del conocimiento, el foco promedio en una pantalla cae alrededor de **47 segundos** antes de cambiar de contexto *(Mark)*, y tras una interrupción externa se requieren en promedio **23 minutos y 15 segundos** para volver a la tarea original al mismo nivel de concentración, debido a que suelen encadenarse en promedio **2 tareas intermedias** (*chain of distraction*) *(Mark, Gudith, & Klocke, 2008)*. Asimismo, alrededor del **57%** de las tareas observadas sufren interrupciones y hasta el **40%** no se retoman de inmediato *(O'Conaill & Frohlich; Mark et al., citados en Parnin & Rugaber, 2009)*.
- **Residuo de atención y decaimiento de metas:** Cambiar de una tarea A inconclusa a una tarea B deja **residuo de atención** en la memoria de trabajo que degrada precisión y velocidad en B *(Leroy, 2009)*. La teoría *Memory for Goals* *(Altmann & Trafton, 2004, 2009)* demuestra que la activación de metas suspendidas decae logarítmicamente con la duración y demanda cognitiva de la interrupción. Usar una pausa breve (*interruption lag*) de **2–8 segundos** para codificar el estado antes de atender la interrupción, o anotar una pista *ready-to-resume* de **30–60 segundos** antes de pausar una tarea inconclusa, reduce sustancialmente el costo de reanudación.
- **Re-comprensión en programación:** En un análisis empírico de **10,000 sesiones** de **85–86 programadores** (y encuesta a 414), solo en el **10%** de las sesiones la edición de código inicia en menos de 1 minuto (*edit lag*), y solo en el **7%** se edita sin navegar antes por otros archivos para reconstruir contexto *(Parnin & Rugaber, 2009, 2010, 2011)*. En promedio, un programador necesita **15–30 minutos** para reconstruir el modelo mental completo tras una interrupción. Las tareas retomadas tras interrupción tienden a duplicar tiempo y tasa de errores *(Czerwinski et al., citado en Parnin & Rugaber)*.
- **Impacto en calidad de software *(evidencia reportada en literatura aplicada / síntesis de Microsoft Research y U. de Zúrich)*:** Proteger bloques continuos de foco (~4 horas diarias) se asocia con reducciones significativas en defectos críticos en producción (reportado hasta `-41%`), mayor detección en *code review* (`+27%`) y mayor satisfacción laboral (`+38%`).

**Matices y contradicciones**
- **Paradigma velocidad–estrés:** En condiciones de laboratorio, trabajadores interrumpidos pueden terminar tareas en *menos* tiempo total que los no interrumpidos acelerando su ritmo para compensar, pero a costa de un aumento marcado en estrés, frustración, presión temporal y esfuerzo mental *(Mark et al., 2008)*.
- **Escala según dominio:** El *resumption lag* en tareas interactivas simples de laboratorio es de `~599 ms` a `4 s` *(Altmann & Trafton, 2004)*, mientras que en ingeniería de software escala a **15–30 min** por la complejidad del modelo mental (arquitectura, flujo de control, estado de variables, intenciones no escritas y ubicación espacial) *(Parnin & Rugaber, 2009–2011)*.
- **Fronteras naturales:** Detenerse en una *frontera natural de tarea* (ej. tras cerrar un método o test) funciona como pista de recuperación y reduce la penalización frente a interrupciones externas abruptas *(Parnin & Rugaber, 2009)*.

**Implicaciones de diseño (`< 15 s`)**
- **Sí capturar:** Conteo de interrupciones en 1 clic sin detener el cronómetro (`interruptions_count`), clasificación simple del bloque (continuo/profundo vs. fragmentado) y pista opcional *ready-to-resume* de 1 línea al pausar una tarea inconclusa.
- **No pedir:** Taxonomía detallada de causas de cada interrupción ni estimación manual del tiempo perdido en recuperar foco.

---

### 3.2 Ritmo circadiano, energía subjetiva, fatiga neurometabólica y límite diario

**Hallazgos empíricos clave**
- **Cronotipo y efecto de sincronía:** En una revisión sistemática PRISMA de **65 estudios**, más del **80%** no encuentran un efecto principal del cronotipo aislado sobre la capacidad cognitiva general; sin embargo, el **45.31%** (29/64) de los estudios en adultos jóvenes (18–45 años) y el **83.33%** (10/12) en adultos mayores (50–95 años) muestran un **efecto de sincronía**: mejor desempeño en atención sostenida, inhibición y memoria de trabajo cuando la tarea coincide con la franja óptima del individuo *(Chauhan et al., 2025)*.
- **Sincronía invertida para creatividad:** En problemas de *insight* creativo (reestructuración conceptual), el rendimiento es mayor en horas **no óptimas** (vespertinos por la mañana; matutinos por la tarde), porque una menor inhibición prefrontal facilita asociaciones semánticas más amplias *(Wieth & Zacks, 2011)*.
- **Base neurometabólica de la fatiga por decisión:** Mediante espectroscopia por resonancia magnética ($\text{}^1\text{H}$-MRS), se demostró que **6.25 horas** de trabajo cognitivo de alta demanda elevan en **10–11%** la concentración de glutamato en la corteza prefrontal lateral (lPFC) respecto a tareas de baja demanda, sin cambios en la corteza visual (V1). Esta acumulación induce una regulación a la baja de la lPFC y produce un **sesgo de bajo costo** (*low-cost bias*: preferencia por decisiones impulsivas y de menor esfuerzo) *(Wiehler et al., 2022)*.
- **Límite diario sostenible y ciclos de foco:** La evidencia sobre práctica deliberada y fatiga prefrontal sitúa el tope diario sostenible de trabajo analítico intenso en **~4 horas acumuladas**, con saturación creciente y mayores tasas de error al superar las **6 horas** *(Wiehler et al., 2022)*. En datos de industria *(DeskTime)*, los ciclos productivos reportados se ubican alrededor de **52/17 min** (y en mediciones post-pandemia en torno a **80/17 min**), con un techo práctico de 4–5 ciclos diarios.
- **Límite de las micro-pausas ($\le 10$ min):** Un meta-análisis de 22 muestras ($N = 2{,}335$) halló que las micro-pausas mejoran significativamente el **vigor** ($d = 0.36, p < .001$) y reducen la **fatiga percibida** ($d = 0.35, p < .001$), pero **no mejoran significativamente el rendimiento global** ($d = 0.16, p = .116$) ni el desempeño en **tareas de alta demanda cognitiva** ($d = -0.09, p = .541$). Solo benefician tareas rutinarias ($d = 0.56$) y creativas ($d = 0.38$); pausas más largas predicen mayor recuperación ($b = 0.07, p = .006$) *(Albulescu et al., 2022)*.

**Matices y huecos de evidencia**
- **Desacople subjetivo–objetivo:** Las micro-pausas generan sensación de vigor pero no limpian el glutamato prefrontal ni restauran el rendimiento analítico complejo; además, las personas son malos jueces metacognitivos de su propio deterioro objetivo mientras trabajan.
- **Hueco de evidencia (energía pre vs. post sesión en apps de `< 15 s`):** Los experimentos de fatiga miden estado pre y post sesión en laboratorio, pero no se identificaron estudios empíricos de *Personal Informatics* que comparen la adherencia y utilidad cotidiana de pedir energía solo al inicio, solo al final o en ambos momentos.

**Implicaciones de diseño (`< 15 s`)**
- **Sí capturar:** Franja horaria automática (`time_slot`), energía inicial en escala `1–5` en 1 toque (`energy_level`), sensación/drenaje al cierre (`perceived_effort`), y distinción de pausas breves ($\le 10$ min) frente a descansos largos ($> 10$ min) cuando se use el temporizador.
- **No pedir:** Cuestionarios psicométricos extensos (NASA-TLX, UMACL) ni doble captura obligatoria de energía en cada sesión.

---

### 3.3 Captura de baja fricción, adherencia y diseño de etiquetas (*Personal Informatics*)

**Hallazgos empíricos clave**
- **Barreras en cascada:** En el modelo de 5 etapas (*Preparación, Colección, Integración, Reflexión, Acción*), la fricción en la **Colección** (como decidir cómo categorizar cada entrada) genera datos incompletos o inconsistentes que degradan directamente la Integración y la Reflexión *(Li, Dey, & Forlizzi, 2010)*.
- **Dinámica real de lapsos y abandono:** El *Lived Informatics Model* *(Epstein et al., 2015)* y el estudio *Beyond Abandonment* ($N = 193$ encuestados, $N = 12$ entrevistas) *(Epstein et al., 2016)* identifican 4 tipos de lapsos (*forgetting*, *upkeep overload*, *intentional skipping*, *suspending*) y muestran que el abandono prematuro se dispara por sobrecarga de mantenimiento y culpa inducida por rachas rotas.
- **Comparación de esquemas de categorización:**
  - *Taxonomías jerárquicas:* Generan parálisis de decisión por herencia única (una tarea técnica cruza varias áreas) y rigidez al evolucionar.
  - *Etiquetas libres puras (folksonomías):* Tienen baja fricción inicial pero sufren el **problema del vocabulario** *(Furnas et al., 1987)*: sinonimia, erratas y fragmentación. En la biblioteca digital de ACM se observaron **>600,000 etiquetas distintas**, la mayoría usadas una sola vez, hundiendo el *recall* *(Zelevinsky, Wang, & Tunkelang, 2008)*.
  - *Clasificación facetada ligera:* Descompone cada registro en **3 a 4 dimensiones ortogonales** con vocabulario controlado en chips de 1 toque, habilitando cruces multidimensionales (*visual cuts*) sin fatiga de categorización.

**Matices y huecos de evidencia**
- **Captura híbrida (automática + semántica ligera):** La captura pasiva pura carece de semántica (la ventana activa no indica intención ni profundidad cognitiva); la captura manual pura dispara *upkeep overload*. Lo óptimo es prellenar automáticamente fecha, hora, duración y proyecto reciente, y pedir solo validación semántica en chips.
- **El abandono tras aprender no es fracaso:** Dejar de registrar porque el usuario ya internalizó sus patrones es un resultado positivo *(Epstein et al., 2016)*; lo que debe evitarse es el abandono por fricción o culpa.
- **Hueco de evidencia (límite exacto de etiquetas personales):** La literatura respalda limitar la UI a 3–4 facetas principales y 1–2 actividades por sesión, pero no establece un tope numérico universal de etiquetas totales por usuario antes del abandono.

**Implicaciones de diseño (`< 15 s`)**
- **Sí capturar:** 3–4 facetas ortogonales con chips predefinidos (prellenado inteligente por contexto reciente), autocompletado normalizado para etiquetas transversales opcionales y reanudación tolerante a lapsos (cero castigo por días sin registro).
- **No pedir:** Árboles anidados de categorías ni escritura libre obligatoria de etiquetas al cerrar cada sesión.

---

### 3.4 Uso de IA y agentes en ingeniería de software (2024–2026)

**Hallazgos empíricos clave**
- **Paradoja de productividad (*greenfield* vs. *brownfield*):** En tareas aisladas o nuevas, GitHub Copilot aceleró la ejecución en **+55.8%** *(Peng et al., 2023)*. En contraste, el ensayo controlado aleatorizado (RCT) de **METR** con 16 mantenedores senior en sus propios repositorios complejos (246 tareas) encontró que usar IA los volvió **19% más lentos** (IC 95%: `+2%` a `+39%`), pese a que ellos percibieron ser **20% más rápidos** (brecha de percepción de **40 puntos porcentuales**). En la ampliación de METR (febrero 2026; 57 desarrolladores, 800 tareas), tampoco se observó aceleración estadísticamente significativa (`-18%` y `-4%`, intervalos cruzando cero) y apareció un sesgo de selección del `30–50%` por resistencia a trabajar sin IA.
- **Cuello de botella en revisión humana:** En un estudio longitudinal de **802 desarrolladores y 196,212 PRs** (ene 2024–abr 2026), el *throughput* de PRs fusionados subió a **2.09x**, pero duplicó la carga por revisor y llevó a que la revisión automatizada desplazara a la humana *(He et al., 2026, Microsoft Research)*.
- **Deuda técnica, complejidad y mantenimiento posterior:**
  - En repositorios con adopción de Cursor se observaron aumentos de **+30%** en advertencias de análisis estático y **+41%** en complejidad del código *(Ehsani et al., 2026; He et al., 2026)*.
  - Líneas escritas por agentes presentan mayor riesgo de mantenimiento correctivo (**HR = 1.49**, $p < .01$) *(Xia & Miller)* y mayor probabilidad de requerir un PR de corrección en 30 días (**OR = 1.62**), recayendo ~**83%** del mantenimiento continuo en humanos *(Takerngsaksiri et al.)*. Además, el **45.1%** de los PRs agénticos analizados en GitHub requieren arreglos post-revisión *(Watanabe et al., 2025/2026)*.
  - *Datos de industria:* **GitClear** (211M líneas en 2024; 623M cambios hacia 2026) reportó alza del *code churn* (`4.5%` → `5.7%`), caída de refactorización (`-39.9%`) y aumento de duplicación (`+81%`). En seguridad, **Apiiro (2026)** y **DryRun Security** (citados en *OWASP AISVS Appendix C, 2026*) reportaron multiplicación de hallazgos de seguridad y vulnerabilidades en PRs generados por agentes.
- **Deuda de comprensión y *deskilling*:** En un experimento controlado en código legado (*arXiv:2511.02922*), Copilot mejoró velocidad y pruebas aprobadas pero **no mejoró la comprensión del código**. En un experimento de Anthropic con 52 ingenieros aprendiendo *Trio*, el grupo asistido por IA obtuvo **17% menor puntuación de dominio conceptual** al ser evaluado sin IA *(Shen & Tamkin, 2026)*. En encuestas de industria *(Sonar, 2026)*, el **96%** de los desarrolladores declara no confiar plenamente en la corrección funcional del código generado por IA.

**Matices y huecos de evidencia**
- **Heterogeneidad entre agentes y senioridad:** No todos los agentes dejan la misma deuda: un análisis comparativo de cinco agentes autónomos mostró que algunos (p. ej. `Claude Code`) producen menor *churn* post-merge que el promedio humano, mientras otros lo igualan o superan *(Kraishan, 2026)*. Además, los perfiles senior usan modelos mentales previos para auditar a la IA, mientras perfiles menos experimentados enfrentan mayor riesgo de *never-skilling* y acumulación de deuda cognitiva y de intención *(Storey, 2026)*.
- **Hueco de evidencia (validación UX de la escala 0–3):** No existen estudios empíricos en el cuaderno que validen específicamente la usabilidad de una escala ordinal de 4 niveles en 1–2 clics para distinguir uso verificado vs. delegación opaca en sesiones de desarrollo.

**Implicaciones de diseño (`< 15 s`)**
- **Sí capturar:** Nivel de agencia/verificación humana frente a la IA (escala compacta `0–3` en 1 clic) y tipo de actividad para distinguir creación/implementación de revisión/depuración (*verification tax*).
- **No pedir:** Líneas de código generadas, conteo de *prompts* ni métricas de volumen bruto que incentiven deuda técnica.

---

### 3.5 Gamificación ética (SDT) y métricas de productividad sostenible

**Hallazgos empíricos clave**
- **Teoría de la Autodeterminación (SDT) y CET:** La motivación autónoma sostenible requiere satisfacer **autonomía, competencia y relación** (*relatedness*). El feedback **informacional** (contexto y maestría) fortalece competencia y autonomía, mientras el feedback **controlador** (cuotas, presión, vigilancia) las destruye *(Ryan & Deci, 2000, 2020)*.
- **Límite de puntos, niveles y rankings:** En un diseño experimental factorial ($2^4$), los puntos, niveles y *leaderboards* elevaron la **cantidad** de producción (incentivo extrínseco), pero **no mejoraron la competencia percibida ni la motivación intrínseca** *(Mekler et al., 2017)*.
- **Patrones oscuros y rachas punitivas:** Las rachas diarias estrictas explotan la aversión a la pérdida, desplazando la motivación hacia regulación introyectada (culpa/ansiedad) y empujando al sobretrabajo en días de descanso.
- **Métricas multidimensionales (SPACE y DevEx):** El marco **SPACE** exige combinar al menos **3 de 5 dimensiones** e incluir siempre satisfacción/bienestar perceptual, advirtiendo contra evaluar *Activity* (horas/commits) de forma aislada *(Forsgren et al., 2021)*. **DevEx** prioriza ciclos de feedback, carga cognitiva y tiempo de *flow* *(Noda et al., 2023)*.
- **Penalización de la IA y *Shadow AI*:** Medir horas trabajadas o volumen bruto castiga a quien resuelve problemas más rápido con IA. En encuestas de industria *(Worklytics)*, hasta un **57%** de trabajadores oculta el uso de IA (*Shadow AI*) por temor a cuotas más altas o penalización.

**Matices**
- **Dualidad del diseño gamificado:** Estudios de campo sugieren que la gamificación bien diseñada puede correlacionar positivamente con bienestar y eficiencia *(Kamal et al., 2025; Dahlstrøm)*, siempre que el feedback sea informacional y no controlador. Asimismo, cualquier fricción deliberada para verificar código de IA (*Frictional AI*) debe ser una elección informacional del usuario para no violar la autonomía (SDT).

**Implicaciones de diseño (`< 15 s`)**
- **Sí reforzar:** Bloques continuos de foco, honestidad al registrar interrupciones o bloqueos, verificación humana consciente y objetivos en **ventanas semanales flexibles** con días de descanso protegidos.
- **No incluir:** Rachas diarias punitivas, *leaderboards*, cuotas de horas brutas ni castigos por usar IA de forma eficiente.

---

## 4. Traducción a diseño de `v1.1` *(decisiones cerradas)*

> Esta sección traduce los 5 ejes anteriores en las **4 decisiones técnicas aprobadas** para implementar `HU-004` (Alembic), `HU-005` (Modo Trabajo) y `HU-006` (Etiquetas y analítica) en **Heurix `v1.1`**, reutilizando al máximo la tabla `study_sessions` existente en `app/models.py`.

### 4.1 Esquema mínimo de sesión en modo `work` (`< 15 s`)

Gran parte de las variables respaldadas por la evidencia **ya existen** en `study_sessions` (`app/models.py`). El cambio clave en `subjects` es agregar `tracking_mode` (`study` | `work`, por defecto `study`) y adaptar la captura según el modo:

| Campo | Estado en `work` | Mapeo / cambio en BD (`Alembic`) | Justificación empírica |
|---|---|---|---|
| **Proyecto** (`subject_id`) | Obligatorio *(prellenado)* | Existente (`subjects.tracking_mode = 'work'`) | Faceta 1 — Personal Informatics *(Epstein et al., 2015)*. |
| **Duración y franja** (`start_time`, `end_time`, `duration_minutes`, `time_slot`) | Automático *(cronómetro)* | Existente | Base para efecto de sincronía y saturación diaria *(Chauhan et al., 2025; Wiehler et al., 2022)*. |
| **Modo de bloque** (`work_block_type`: `profundo` \| `fragmentado` \| `superficial`) | Obligatorio *(1 clic, sugerido según interrupciones)* | **Nueva columna nullable** en `study_sessions` (`VARCHAR(20)`) | Distingue trabajo profundo de fragmentado *(Parnin & Rugaber, 2009; Leroy, 2009)*. |
| **Interrupciones** (`interruptions_count`) | 1 clic en vivo *(botón `Int`, default `0`)* | Existente | Cuantifica fragmentación sin cortar la sesión *(Mark et al., 2008)*. |
| **Energía inicial** (`energy_level`, `1–5`) | Obligatorio *(1 toque al iniciar)* | Existente | Ritmo circadiano y calibración de carga *(Chauhan et al., 2025)*. |
| **Energía final** (`post_energy_level`, `1–5`) | **Opcional de 1 toque al cerrar** *(recomendado)* | **Nueva columna nullable** en `study_sessions` (`INTEGER`, `CHECK 1..5`) | Permite calcular el cambio de energía ($\Delta E = E_{\text{final}} - E_{\text{inicial}}$) para identificar tareas que drenan vs. mantienen flujo. |
| **Actividad principal** (`activities` JSONB) | Obligatorio *(1–2 chips fijos)* | Existente *(catálogo fijo de 7 chips para `work`)* | Faceta 3 — evita fragmentación de gráficas y separa creación vs. retrabajo *(He et al., 2026)*. |
| **Sensación al cierre** (`perceived_effort`: `Fluida` \| `Retadora` \| `Pesada` \| `Me atoré`) | Obligatorio *(1 toque al cerrar)* | Existente | Dimensión perceptual exigida por `SPACE` *(Forsgren et al., 2021)*. |
| **Agencia e IA en desarrollo** (`ai_delegation_level`, `0–3`) | Obligatorio *(1 clic, etiquetas de `work`)* | Existente *(semántica adaptada a `work`)* | Distingue uso verificado vs. delegación opaca *(METR; Shen & Tamkin, 2026)*. |
| **Tarea / Hito** (`topic_id`) | Opcional | Existente *(nullable; no obligatorio en `work`)* | Faceta 2 — evita fricción en sesiones transversales. |
| **Pista *ready-to-resume*** (`notes`) | Opcional *(prompt suave si cierra en `Me atoré`)* | Existente (`notes TEXT`) | Reduce *resumption lag* y residuo de atención *(Leroy, 2009; Altmann & Trafton, 2009)*. |

**Campos ocultos / desactivados en modo `work`:**
- `delayed_recall_check`, `days_since_last_touch`, `was_in_optimal_window`, `target_exam_date`, estado DSR de `topics` (`estimated_stability_days`, `empirical_difficulty`, `review_count`, `mastery_xp`, `mastery_tier`) y `medium` (hacer nullable vía Alembic o asignar valor neutro automático en `work`).
- `progress_layer`: en modo `work` no evalúa consolidación académica (se marca como `Trabajo` / `No_Aplica` o nullable).

---

### 4.2 Modelo de etiquetas (clasificación facetada ligera + etiquetas transversales)

Para equilibrar **estabilidad analítica** (sin partir gráficas en decenas de categorías) con **libertad para descubrir nuevos conceptos** conforme avanza la práctica de desarrollo *(Furnas et al., 1987; Zelevinsky et al., 2008)*, Heurix separa lo estable de lo flexible:

1. **Faceta 1 — Espacio / Proyecto** (`subject_id`, obligatoria).
2. **Faceta 2 — Tarea / Hito** (`topic_id`, opcional en `work`).
3. **Faceta 3 — Tipo de actividad** (`activities`, **catálogo fijo de 7 chips** en español claro; 1–2 por sesión):
   - `Diseño / Planeación`
   - `Programación`
   - `Depuración / Bugfix`
   - `Pruebas / Revisión`
   - `Investigación`
   - `Documentación`
   - `Gestión / Otros`
4. **Faceta 4 — Etiquetas transversales libres** *(opcionales, aplicables a `study` y `work` — aquí sí se crean libremente)*:
   - **Estructura en PostgreSQL:** tablas `tags (id, name, slug UNIQUE, color, created_at)` y `session_tags (session_id, tag_id, PRIMARY KEY)` con borrado en cascada.
   - **Reglas de baja fricción y limpieza:** normalización automática (`lowercase`, sin espacios extra, `slug` único), autocompletado priorizando etiquetas más usadas y sugerencia visual de no superar ~3 etiquetas por sesión (ej. `#git`, `#docker`, `#alembic`, `#frontend`, `#setup`).

---

### 4.3 Política de IA y XP en modo `work` (gamificación ética basada en SDT)

**Escala de Agencia e IA en modo `work` (`ai_delegation_level` 0–3)**
A diferencia de `study` (donde delegar reduce práctica de recuperación), en desarrollo el criterio decisivo según el Eje 4 es la **comprensión y verificación humana**, no cuánto código escribió el modelo:

| Nivel | Etiqueta en UI (`work`) | Significado operativo | Efecto en XP |
|---|---|---|---|
| **0** | `Sin IA (Brain-First)` | Diseño, programación o depuración manual sin asistencia de LLM. | Sin penalización *(suma `avatar_xp` normal)* |
| **1** | `Asistencia puntual` | Consultas puntuales, docs o autocompletado acotado bajo control total. | Sin penalización *(suma `avatar_xp` normal)* |
| **2** | `Agente verificado` | Co-creación o uso intensivo de copiloto/agente con revisión activa, pruebas y comprensión real del sistema. | Sin penalización *(suma `avatar_xp` normal)* |
| **3** | `Delegación opaca` | Cambios generados por IA aceptados rápido sin comprensión profunda ni verificación completa (señal informativa de posible deuda técnica/de comprensión). | **Honestidad Protegida:** **no resta ni penaliza XP** *(evita Shadow AI; solo se refleja en el espejo analítico)*. |

**Reglas de XP en modo `work`:**
- **`mastery_xp_earned = 0` (siempre en `work`):** La XP de maestría y los rangos DSR pertenecen únicamente al aprendizaje y consolidación de memoria (`study`). Así no se contaminan las métricas de estudio.
- **`avatar_xp_earned` (hábito, foco y honestidad):**
  - Se otorga por **sesión registrada con honestidad** y reconoce la **calidad de foco** (p. ej. bonificación informacional suave por completar bloques profundos/continuos), **sin escalar linealmente por horas brutas más allá del tope saludable (~4 h/día de trabajo profundo)** para no fomentar sobretrabajo ni burnout *(Wiehler et al., 2022; Forsgren et al., 2021)*.
  - **Sin rachas diarias punitivas:** La constancia se mide en **ventanas semanales flexibles** (p. ej. días activos por semana con descanso protegido), alineado con SDT *(Ryan & Deci, 2000, 2020; Mekler et al., 2017)*.
  - **Honestidad Protegida:** Reportar `Me atoré`, múltiples interrupciones o `Nivel 3 (Delegación opaca)` nunca quita XP.

---

### 4.4 Catálogo de visualizaciones del dashboard (cero duplicación — Munzner, 2014)

Se implementará un filtro global de vistas (`Estudio | Trabajo | Todo`) mostrando siempre el tamaño de muestra ($n$) y aplicando umbral mínimo ($n \ge 15$) antes de mostrar cruces interpretativos. Para **evitar duplicar gráficas existentes**, el dashboard se organiza en tres grupos:

- **Solo en `Estudio` *(existentes, sin cambios)*:** *Mapa de Ventana Óptima de Repaso*, *Sensación Inmediata vs. Retención Real*, *Volumen Bruto vs. Consolidado* y *Evidencia por Estrategia*.
- **Compartidas / adaptadas *(2 existentes que se adaptan al filtro, sin duplicarse)*:**
  1. **Mapa Circadiano: Energía × Franja** *(existente `renderHeatmap`)*
     - *Pregunta que responde (2.A / 2.B):* ¿En qué franjas horarias sostengo trabajo profundo y con qué energía?
     - *Adaptación en `work`:* `Franja horaria × Energía inicial (1–5)` codificado por **luminancia** (`% de sesiones en bloque profundo / Fluida` y $\Delta E$ promedio en tooltip).
  2. **Radiografía de Agencia e IA** *(existente `renderAiAgencyChart`)*
     - *Pregunta que responde (2.D):* ¿Cómo distribuyo mi trabajo entre `Brain-First`, `Agente verificado` y `Delegación opaca`, y qué tanto retrabajo (`Depuración / Bugfix`) aparece por proyecto?
     - *Adaptación en `work`:* Reetiqueta los niveles `0–3` a verificación/comprensión humana y añade desglose por actividad (`Depuración / Bugfix` vs. creación) con $n$ explícito.
- **Solo 2 visualizaciones NUEVAS dedicadas a `Trabajo`:**
  3. **Impacto de la Fragmentación** *(nueva)*
     - *Pregunta que responde (2.A):* ¿Cómo degradan las interrupciones mi sensación de avance y continuidad?
     - *Variables y codificación:* `Conteo de interrupciones (0, 1–2, 3+)` × `Sensación al cierre` en **barras apiladas al 100%** (posición en escala común + longitud).
  4. **Curva de Saturación y Drenaje Diario** *(nueva)*
     - *Pregunta que responde (2.A / 2.B):* ¿Cuántas horas de trabajo profundo sostengo al día antes de drenarme o atorarme?
     - *Variables y codificación:* `Horas acumuladas de trabajo profundo en el día` (eje X, con **línea de referencia visual en ~4 h** y banda de alerta en `6 h`) × **cambio de energía ($\Delta E$ promedio)** y tasa de sesiones `Pesada / Me atoré` (eje Y, *dot/line plot*).

---

## 5. Banco de referencias

### A. Trabajo profundo, residuo de atención e interrupciones en programación
- **Altmann, E. M., & Trafton, J. G. (2004).** *Task interruption: Resumption lag and the role of cues.* Proceedings of the Cognitive Science Society.
- **Altmann, E. M., & Trafton, J. G. (2009).** *The effect of interruption duration and demand on resuming suspended goals.* Journal of Experimental Psychology: Applied.
- **Czerwinski, M., Horvitz, E., & Wilhite, S. (2004).** *A diary study of task switching and interruptions.* CHI / ACM *(citado en Parnin & Rugaber)*.
- **Leroy, S. (2009).** *Why is it so hard to do my work? The challenge of attention residue when switching between work tasks.* Organizational Behavior and Human Decision Processes.
- **Mark, G., Gudith, D., & Klocke, U. (2008).** *The cost of interrupted work: More speed and stress.* CHI / ACM.
- **O'Conaill, B., & Frohlich, D. (1995).** *Timespace in the workplace: Dealing with interruptions.* CHI / ACM *(citado en Parnin & Rugaber)*.
- **Parnin, C., & Rugaber, S. (2009 / 2010 / 2011).** *Resumption strategies for interrupted programming tasks.* ICPC / Software Quality Journal, Georgia Tech.
- **Parnin, C. (s. f.).** *Programmer information needs after memory failure.* Georgia Institute of Technology.

### B. Ritmo circadiano, fatiga neurometabólica y recuperación
- **Albulescu, P., Macsinga, I., Rusu, A., Sulea, C., Bodnaru, A., & Tulbure, B. T. (2022).** *"Give me a break!" A systematic review and meta-analysis on the efficacy of micro-breaks for increasing well-being and performance.* PLOS ONE.
- **Chauhan, S., et al. (2025).** *Chronotype and synchrony effects in human cognitive performance: A systematic review.* Chronobiology International.
- **Wiehler, A., Branzoli, F., Adanyeguh, I., Mochel, F., & Pessiglione, M. (2022).** *A neuro-metabolic account of why daylong cognitive work alters the control of economic decisions.* Current Biology.
- **Wieth, M. B., & Zacks, R. T. (2011).** *Time of day effects on problem solving: When the non-optimal is optimal.* Thinking & Reasoning.
- *(Industria)* **DeskTime.** *Reportes empíricos sobre ciclos de trabajo y descanso (52/17 y 80/17).*

### C. Personal Informatics, adherencia y categorización facetada
- **Epstein, D. A., Ping, A., Fogarty, J., & Munson, S. A. (2015).** *A lived informatics model of personal informatics.* UbiComp / ACM.
- **Epstein, D. A., Caraway, M., Johnston, C., Ping, A., Fogarty, J., & Munson, S. A. (2016).** *Beyond abandonment to next steps: Understanding and designing for life after personal informatics tool use.* CHI / ACM.
- **Furnas, G. W., Landauer, T. K., Gomez, L. M., & Dumais, S. T. (1987).** *The vocabulary problem in human-system communication.* Communications of the ACM.
- **Li, I., Dey, A., & Forlizzi, J. (2010).** *A stage-based model of personal informatics systems.* CHI / ACM.
- **White, R. (Ed.) (2008).** *HCIR 2008: Second Workshop on Human-Computer Interaction and Information Retrieval.* Microsoft Research / HCIR.
- **Zelevinsky, V., Wang, J., & Tunkelang, D. (2008).** *Supporting exploratory search for the ACM Digital Library.* HCIR '08.

### D. IA y agentes autónomos en ingeniería de software (2024–2026)
- **Ehsani, R., Rawal, S., Cai, Y., & Chatterjee, P. (2026).** *Faster code, deeper debt? A multivocal literature review on technical debt and its early signs in LLM-assisted software development.* arXiv:2606.14796 / ACM TOSEM.
- **He, H., Agarwal, S., Denisov-Blanch, Y., Azaletskiy, P., Koyejo, S., & Vasilescu, B. (2026).** *AI writes faster than humans can review: A longitudinal study of an enterprise "2x" mandate.* Microsoft Research / arXiv:2607.01904.
- **Kraishan, O. (2026).** *Not all agents are equal: Code quality and post-merge maintenance across five autonomous coding agents in the wild.* arXiv:2609.17598.
- **METR (2025 / feb 2026).** *Measuring the impact of early-2025/2026 AI on experienced open-source developer productivity (RCT y actualización longitudinal).*
- **OWASP AISVS (2026).** *Appendix C: AI Secure Coding.* GitHub (OWASP).
- **Peng, S., Kalliamvakou, E., Cihon, P., & Demirer, M. (2023).** *The impact of AI on developer productivity: Evidence from GitHub Copilot.* arXiv:2302.06590.
- **Shen, J. H., & Tamkin, A. (2026).** *How AI assistance impacts the formation of coding skills.* Anthropic / arXiv:2601.20245.
- **Storey, M.-A. (2026).** *Cognitive and intent debt in AI-assisted software engineering* *(citado en síntesis del cuaderno)*.
- **Takerngsaksiri, W., et al.** *Estudio empírico sobre mantenimiento post-merge y PRs correctivos en código generado por agentes.*
- **Watanabe, M., Li, H., Kashiwa, Y., Reid, B., Iida, H., & Hassan, A. E. (2025/2026).** *On the use of agentic coding: An empirical study of pull requests on GitHub.* ACM TOSEM.
- **Xia, Y., & Miller, C.** *Análisis de supervivencia y riesgo de mantenimiento correctivo en líneas escritas por agentes.*
- **arXiv:2511.02922.** *Experimento controlado sobre asistencia con Copilot, pruebas y comprensión en código legado.*
- *(Industria)* **GitClear (2024–2026)** (*code churn*, refactorización y duplicación); **Sonar (2026)** (*brecha de confianza en código IA*); **Apiiro (2026)** y **DryRun Security** (*seguridad en PRs agénticos*); **Augment Code** (*habilidades de depuración en equipos junior*).

### E. Gamificación ética, productividad sostenible y visualización
- **Dahlstrøm, C. (s. f.).** *Impacts of gamification on intrinsic motivation.* NTNU.
- **Forsgren, N., Storey, M.-A., Maddila, C., Zimmermann, T., Houck, B., & Butler, J. (2021).** *The SPACE of developer productivity.* Communications of the ACM.
- **Kamal, M. H., Khan, A., Fatima, T., & Adan, W. (2025).** *Gamification as a predictor of work efficiency and psychological wellbeing among Pakistani digital nomads.* Insights-Journal of Life and Social Sciences.
- **Mekler, E. D., Brühlmann, F., Tuch, A. N., & Opwis, K. (2017).** *Towards understanding the effects of individual gamification elements on intrinsic motivation and performance.* Computers in Human Behavior.
- **Munzner, T. (2014).** *Visualization Analysis and Design.* A K Peters / CRC Press.
- **Noda, A., Storey, M.-A., Forsgren, N., & Greiler, M. (2023).** *DevEx: What actually drives productivity.* ACM Queue / Communications of the ACM.
- **Ryan, R. M., & Deci, E. L. (2000 / 2020).** *Self-Determination Theory and the facilitation of intrinsic motivation, social development, and well-being.* American Psychologist / Contemporary Educational Psychology.
- *(Industria)* **Worklytics / The Data Experts.** *Encuestas sobre ocultamiento de uso de IA (Shadow AI).*
