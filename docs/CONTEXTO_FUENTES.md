# Contexto Científico de Referencia — StudyTracker (v2.1)

> **Propósito:** Síntesis estructurada de la evidencia empírica y banco maestro de referencias que fundamentan cada decisión de diseño de **StudyTracker**: protocolo de captura conductual, motor dual de tiempo, indicadores derivados, visualizaciones (*Espejo Analítico Visual*) y gamificación ética de doble progresión.

---

## 1. Arquitectura Cognitiva, Dificultad Deseable e Ilusiones Metacognitivas

- **Aprendizaje vs. Rendimiento (*Performance vs. Learning*):** El desempeño inmediato durante una sesión de estudio es un mal predictor de retención a largo plazo; el aprendizaje real solo se verifica tras un intervalo diferido *(Bjork, 1994; Bjork & Bjork, 2011; Roediger & Karpicke, 2006)*.
  - **Ilusión de fluidez / competencia:** La facilidad momentánea al releer o recibir respuestas rápidas se confunde con dominio real *(Benjamin, Bjork, & Schwartz, 1998; Koriat & Bjork, 2005)*.
  - **Hipótesis del esfuerzo malinterpretado:** Los estudiantes suelen interpretar el esfuerzo mental productivo como señal de mal aprendizaje *(Kirk-Johnson, Galla, & Fraundorf, 2019; Fralick & Yan, 2025)*.
  - **Corrección empírica de creencias:** Explicar la teoría no basta para romper estas ilusiones; lo que cambia la conducta es ver los propios resultados de sensación inmediata frente a retención diferida lado a lado *(Yan, Bjork, & Bjork, 2016)*.
- **Nueva Teoría del Desuso (*New Theory of Disuse*):** La memoria se modela mediante dos fuerzas independientes: *Fuerza de Almacenamiento* ($S$, durabilidad) y *Fuerza de Recuperación* ($R$, accesibilidad momentánea). La ganancia de almacenamiento es inversamente proporcional a la facilidad con que se recordó: $\Delta S \propto f(1/R)$ *(Bjork & Bjork, 2011 / 2020)*.
- **Teoría de Carga Cognitiva y Efecto de Inversión de la Pericia:**
  - *Carga intrínseca* (complejidad del tema), *carga extraña* (fricción inútil o ruido de interfaz que debe eliminarse) y *carga germana* (esfuerzo dedicado a construir esquemas) *(Sweller, 1988)*.
  - Los novatos en temas de alta interactividad se benefician inicialmente de **ejemplos resueltos y andamiaje gradual**; conforme aumenta la pericia, ese andamiaje estorba y debe ceder paso a recuperación activa y entrelazado *(Kalyuga et al., 2003; Chen, Kalyuga, & Sweller, 2015–2018; Pyke, Lunau, & Javadi, 2024)*.
- **Estrategias validadas y flujo híbrido (Cuaderno + Obsidian):**
  - *Recuperación activa (Testing Effect):* Supera ampliamente a reestudiar ($g = 0.50\text{–}0.51$; $61\%$ vs. $40\%$ a una semana) e incluso a mapas conceptuales elaborativos en pruebas diferidas *(Roediger & Karpicke, 2006; Karpicke & Blunt, 2011; Rowland, 2014; Adesope, Trevisan, & Sundararajan, 2017)*. Requiere feedback correctivo tras el intento *(Roediger & Butler, 2011)*.
  - *Efecto de generación y pretesting:* Intentar producir una respuesta o esquema antes de ver la solución —incluso fallando— potencia la codificación posterior *(Slamecka & Graf, 1978; Brown, Roediger, & McDaniel, 2014)*.
  - *Auto-cuestionamiento (Obsidian):* Formular y responder preguntas propias supera a resumir o repasar apuntes literales a una semana *(King, 1992)*.
  - *Entrelazado (Interleaving):* Efectivo globalmente ($g = 0.42$), en categorización visual ($g = 0.67$), matemáticas ($g = 0.34$) y física ($+50\%$ a $+125\%$ en transferencia), mientras que bloquear solo supera al entrelazado en listas aisladas ($g = -0.39$) o al inicio para descubrir la estructura base *(Rohrer, 2012; Carvalho & Goldstone, 2014; Brunmair & Richter, 2019; Yan et al., 2020; Samani & Pan, 2021)*. Los estudiantes tienden por defecto a bloquear temas relacionados y alternar materias no relacionadas *(Hartwig, Rohrer, & Dedrick, 2022; Yan & Sana)*.
  - *Ranking de utilidad:* Alta (práctica distribuida, práctica de recuperación); Moderada (interrogación elaborativa, autoexplicación, entrelazado); Baja (relectura, subrayado, resúmenes literales) *(Dunlosky et al., 2013)*.

---

## 2. Memoria Temporal, Espaciado y Consolidación

- **Efecto de Espaciado y Cresta Temporal Óptima:** Distribuir las sesiones en el tiempo mejora la retención entre $10\%$ y $30\%$ frente al estudio masivo (*cramming*), aunque el $72\%$ de los estudiantes crea erróneamente que el estudio masivo funciona mejor *(Cepeda et al., 2006; Kornell, 2009; Carpenter et al., 2012)*. La brecha óptima equivale aproximadamente al $10\text{–}20\%$ del intervalo objetivo de retención *(Cepeda et al., 2008)*. Para horizontes cortos ($\le 7\text{ días}$) funcionan bien intervalos contractivos; para horizontes largos ($\ge 35\text{ días}$), intervalos iguales o expansivos *(Küpper-Tetzel, Kapler, & Wiseheart, 2014)*.
- **Consolidación dependiente del sueño:** El repaso espaciado requiere ciclos de sueño entre sesiones para la reactivación hipocampal y consolidación sináptica *(Diekelmann & Born, 2010)*. Esto justifica exigir $\Delta t \ge 1\text{ día}$ para el micro-chequeo diferido y aplicar un factor anti-*cramming* en múltiples bloques del mismo tema en el mismo día.
- **Modelo DSR (SuperMemo / FSRS):** Modela la memoria por tema mediante *Dificultad* ($D$), *Estabilidad* ($S$, días para decaer la accesibilidad) y *Accesibilidad* ($R(\Delta t) = e^{-\Delta t / S}$). Respalda tanto el **Mapa de Ventana Óptima de Repaso** como el almacenamiento basado en log de eventos crudos *(Woźniak / FSRS)*.
- **Variación contextual y transferencia:** Variar horarios/entornos fortalece múltiples rutas de recuperación *(Smith & Vela, 2001)*, y aplicar espontáneamente un concepto previo en otra materia o proyecto constituye la evidencia más fuerte de transferencia *(Rohrer & Pashler, 2016)*.

---

## 3. Generación Propia, Soporte Físico y Deuda Cognitiva por IA

- **Delegación Cognitiva (*Cognitive Offloading*):** Delegar procesos mentales mejora el rendimiento inmediato a costa de la práctica interna y distorsiona los juicios metacognitivos sobre cuánto se sabe realmente *(Risko & Gilbert, 2016)*. Por ello StudyTracker reemplaza porcentajes manuales estimados por una **escala conductual discreta (`Nivel 0` a `Nivel 3`)**.
- **Delegación Autónoma vs. Dependiente:** En un estudio longitudinal ($n = 589$), la delegación *dependiente* predijo transferencia de agencia cognitiva ($\beta = 0.35$) y menor motivación intrínseca, mientras que la delegación *autónoma* operó de manera prácticamente independiente ($r = 0.08$) *(Zhu et al., 2026)*.
- **Impacto empírico de LLMs sin guardrails vs. andamiaje socrático:**
  - *Bastani et al. (2025, PNAS):* En un ensayo con $\approx 1{,}000$ estudiantes, ChatGPT sin restricciones elevó el rendimiento en práctica ($+48\%$) pero redujo el desempeño en examen sin IA ($-17\%$); la versión tutor con pistas socráticas eliminó esa pérdida.
  - *Kosmyna et al. (2025, MIT Media Lab):* Registros EEG mostraron menor conectividad neuronal y menor sentido de autoría cuando se comenzó con LLM desde el inicio, efectos que se evitaron cuando el estudiante generó primero sin herramientas (*Brain-First*).
- **Soporte físico (*Paper-First*):** Escribir a mano o esquematizar la lógica en papel antes de consultar una IA ralentiza la transcripción, fuerza el parafraseo/generación y mejora la capacidad de verificación posterior *(Slamecka & Graf, 1978; Paper-first knowledge engineering, 2026)*.

---

## 4. Motivación Sostenible y Gamificación Ética

- **Teoría de la Autodeterminación y Efecto de Sobrejustificación:** Las recompensas extrínsecas *esperadas y controladoras* ligadas a la mera asistencia erosionan la motivación intrínseca, mientras que el feedback informativo y las recompensas variables/inesperadas la protegen *(Deci, Koestner, & Ryan, 1999)*.
- **Marco Octalysis y Gamificación *White Hat*:** Se priorizan *Core Drive 1* (Significado), *Core Drive 2* (Desarrollo y Logro), *Core Drive 3* (Empoderamiento y Feedback), *Core Drive 4* (Propiedad — Avatar/Temas) y *Core Drive 7* (Imprevisibilidad — Cofres *Gacha*/*Shiny*). Se descartan *Core Drive 8* (Pérdida/Evitación, como rachas diarias punitivas) y *Core Drive 6* (Escasez coercitiva) *(Chou)*.
- **Principios operativos en StudyTracker:**
  - **Honestidad Protegida (Candado Anti-Trampa):** Reportar olvido, bloqueos (`Me atoré`) o delegación total (`Nivel 3`) **nunca** penaliza la XP de Avatar ni los cofres.
  - **Doble Progresión:** `XP de Avatar` (hábito y honestidad, permanente) separada de `XP de Maestría` (aprendizaje activo con anti-*cramming* y $M_{\text{IA}}$).
  - *Private Failure, Public Progress* y *Reward the pull, not the attendance*.

---

## 5. Principios de Visualización de Datos (Munzner, 2014)

- **Espejo Analítico Visual (*Human-in-the-Loop*):** La interfaz prescinde de coaching textual invasivo y aprovecha el sistema visual humano mediante líneas y franjas de referencia para revelar patrones directamente en los gráficos.
- **Marco *What–Why–How* y Jerarquía de Canales:** Priorizar **posición en escala común** y **longitud** (dot plots, dumbbell plots, barras apiladas al $100\%$) sobre ángulos o áreas (evitando gráficos de pastel para comparaciones), reservando el tono de color para categorías y la luminancia para matrices de calor.
- **Muestra mínima y comparación honesta:** Usar *small multiples* para contrastar estrategias (secuencia y soporte físico) e incluir siempre el tamaño de muestra ($n$), aplicando un umbral mínimo ($n \ge 15$) antes de cruzar variables experimentales.

---

## 6. Banco Maestro de Referencias

### A. Dificultades Deseables, Recuperación Activa e Ilusiones Metacognitivas
- **Adesope, O. O., Trevisan, D. A., & Sundararajan, N. (2017).** *Rethinking the use of tests: A meta-analysis of practice testing.* Review of Educational Research.
- **Benjamin, A. S., Bjork, R. A., & Schwartz, B. L. (1998).** *The mismeasure of memory: When retrieval fluency is misleading as a metamnemonic index.*
- **Bjork, R. A. (1994).** *Memory and metamemory considerations in the training of human beings.* MIT Press.
- **Bjork, E. L., & Bjork, R. A. (2011 / 2020).** *Making things hard on yourself, but in a good way: Creating desirable difficulties to enhance learning.*
- **Brown, P. C., Roediger, H. L., & McDaniel, M. A. (2014).** *Make It Stick: The Science of Successful Learning.*
- **Dunlosky, J., Rawson, K. A., Marsh, E. J., Nathan, M. J., & Willingham, D. T. (2013).** *Improving students' learning with effective learning techniques.* Psychological Science in the Public Interest, 14(1), 4–58.
- **Fralick, C. M., & Yan, V. X. (2025).** *Testing the misinterpreted effort hypothesis: Reframing effort changes perceived effort and its relationship to perceived learning, but does not affect decisions to interleave.*
- **Karpicke, J. D., & Blunt, J. R. (2011).** *Retrieval practice produces more learning than elaborative studying with concept mapping.* Science, 331, 772–775.
- **King, A. (1992).** *Comparison of self-questioning, summarizing, and notetaking-review as strategies for learning from lectures.* American Educational Research Journal, 29, 303–323.
- **Kirk-Johnson, A., Galla, B. M., & Fraundorf, S. H. (2019).** *Perceiving effort as poor learning: The misinterpreted-effort hypothesis.*
- **Koriat, A., & Bjork, R. A. (2005).** *Illusions of competence in monitoring one's knowledge during study.* JEP: Learning, Memory, and Cognition, 31, 187–194.
- **Roediger, H. L., & Butler, A. C. (2011).** *The critical role of retrieval practice in long-term retention.* Trends in Cognitive Sciences.
- **Roediger, H. L., & Karpicke, J. D. (2006).** *Test-enhanced learning: Taking memory tests improves long-term retention.* Psychological Science.
- **Rowland, C. A. (2014).** *The effect of testing versus restudy on retention: A meta-analytic review of the testing effect.*
- **Slamecka, N. J., & Graf, P. (1978).** *The generation effect: Delineation of a phenomenon.*

### B. Espaciado, Memoria Dinámica y Consolidación
- **Carpenter, S. K., Cepeda, N. J., Rohrer, D., Kang, S. H. K., & Pashler, H. (2012).** *Using spacing to enhance diverse forms of learning.* Educational Psychology Review, 24, 369–378.
- **Cepeda, N. J., Pashler, H., Vul, E., Wixted, J. T., & Rohrer, D. (2006).** *Distributed practice in verbal recall tasks: A review and quantitative synthesis.*
- **Cepeda, N. J., Vul, E., Rohrer, D., Wixted, J. T., & Pashler, H. (2008).** *Spacing effects in learning: A temporal ridgeline of optimal retention.* Psychological Science.
- **Diekelmann, S., & Born, J. (2010).** *The memory function of sleep.* Nature Reviews Neuroscience.
- **Kornell, N. (2009).** *Optimising learning using flashcards: Spacing is more effective than cramming.* Applied Cognitive Psychology.
- **Küpper-Tetzel, C. E., Kapler, I. V., & Wiseheart, M. (2014).** *Contracting, equal, and expanding learning schedules: The optimal distribution of learning sessions depends on retention interval.* Memory & Cognition.
- **Smith, S. M., & Vela, E. (2001).** *Environmental context-dependent memory: A review and meta-analysis.*
- **Woźniak, P. / SuperMemo & FSRS (Modelo DSR).** *Three-component model of memory: Difficulty ($D$), Stability ($S$), Retrievability ($R$).*

### C. Entrelazado (*Interleaving*), Carga Cognitiva y Límites del Andamiaje
- **Brunmair, M., & Richter, T. (2019).** *Similarity matters: A meta-analysis of interleaved learning and its moderators.* Psychological Bulletin.
- **Carvalho, P. F., & Goldstone, R. L. (2014, 2015).** *Sequential Attention Theory / Attentional bias framework.*
- **Chen, O., Kalyuga, S., & Sweller, J. (2015–2018).** *Interacción entre interactividad de elementos, ejemplos resueltos y efecto de generación/testing.*
- **Hartwig, M. K., Rohrer, D., & Dedrick, R. F. (2022).** *Scheduling math practice: Students' underappreciation of spacing and interleaving.* JEP: Applied.
- **Kalyuga, S., Ayres, P., Chandler, P., & Sweller, J. (2003).** *The expertise reversal effect.* Educational Psychologist.
- **Kornell, N., & Bjork, R. A. (2008).** *Learning concepts and categories: Is spacing the "enemy of induction"?* Psychological Science.
- **Little, J. L., & Nepangue (2025); Little et al. (2025).** *Moderación del entrelazado según estrategia (extracción de reglas vs. similitud) y toma de notas.*
- **Pyke, W., Lunau, J., & Javadi, A. H. (2024).** *Does difficulty moderate learning? A comparative analysis of the desirable difficulties framework and cognitive load theory.* Quarterly Journal of Experimental Psychology.
- **Rohrer, D. (2012); Rohrer, D., & Pashler, H. (2016); Rohrer, D., & Taylor, K. (2007).** *Interleaving helps students distinguish among similar concepts.*
- **Samani, J., & Pan, S. C. (2021).** *Interleaved practice enhances memory and problem-solving ability in undergraduate physics.* npj Science of Learning.
- **Sana, F., Yan, V. X., & Kim, J. A. (2017).** *Study sequence matters for the inductive learning of cognitive concepts.* Journal of Educational Psychology, 109(1), 84–98.
- **Sweller, J. (1988).** *Cognitive load during problem solving: Effects on learning.* Cognitive Science.
- **Yan, V. X., Bjork, E. L., & Bjork, R. A. (2016).** *On the difficulty of mending metacognitive illusions.* JEP: General.
- **Yan, V. X., & Sana, F.** *Scheduling across concepts vs. unrelated domains.* Journal of Educational Psychology.
- **Yan, V. X., et al. (2020); Yan, V. X., & Schuetze, B. (2021).** *Two-stage framework of sequencing effects.*

### D. Delegación Cognitiva (*Cognitive Offloading*) e Impacto de la IA
- **Bastani, H., et al. (2025).** *Generative AI without guardrails can harm learning.* PNAS.
- **Kosmyna, N., et al. (2025).** *Your Brain on ChatGPT (MIT Media Lab — estudio EEG).*
- **Paper-first knowledge engineering (2026).** *Paper-first knowledge engineering as a pedagogical framework for cognitive agency in AI-assisted learning.*
- **Risko, E. F., & Gilbert, S. J. (2016).** *Cognitive offloading.* Trends in Cognitive Sciences.
- **Zhu et al. (2026).** *Dependent vs. autonomous cognitive offloading.* Frontiers in Psychology.

### E. Visualización de Datos y Motivación / Gamificación
- **Chou, Y.** *Octalysis Framework & Gamified Retrieval Design (8 Core Drives; White Hat vs. Black Hat Gamification).*
- **Deci, E. L., Koestner, R., & Ryan, R. M. (1999).** *A meta-analytic review of experiments examining the effects of extrinsic rewards on intrinsic motivation.*
- **Munzner, T. (2014).** *Visualization Analysis and Design.* A K Peters / CRC Press.
