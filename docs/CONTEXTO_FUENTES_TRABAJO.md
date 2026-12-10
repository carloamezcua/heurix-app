# Contexto de Investigación — Trabajo Intelectual, Energía, Etiquetas e IA (Fase 0)

**Estado:** Base inicial (en construcción co-construida — `HU-002`)  
**Fecha de inicio:** 2026-12-10  
**Complementa a:** `docs/CONTEXTO_FUENTES.md` *(enfoque de ciencia cognitiva del estudio)*

---

## 1. Propósito de este documento

Antes de diseñar nuevas tablas, migraciones con Alembic, etiquetas o reglas de gamificación para `v1.1`, este documento busca replicar el rigor de `docs/CONTEXTO_FUENTES.md` aplicado al **trabajo intelectual y desarrollo de proyectos**:

1. Formular las **preguntas reales** que queremos que nuestros propios datos respondan.
2. Revisar **evidencia científica y marcos prácticos** sobre foco, energía, fragmentación, etiquetado ligero y uso de IA/agentes en desarrollo.
3. Derivar un **modelo mínimo de captura** (baja fricción diaria) y un conjunto de **visualizaciones e indicadores honestos** que no distorsionen las métricas de estudio.

> **Principio rector:** Ningún campo entra al formulario ni a PostgreSQL si no responde al menos una pregunta concreta de la Sección 2.

---

## 2. Preguntas semilla que queremos responder con nuestros datos

*(Lista inicial para refinar y priorizar antes de buscar fuentes.)*

### A. Tiempo, foco y ritmo circadiano
- ¿En qué franjas del día produzco trabajo profundo sostenido frente a trabajo fragmentado o superficial?
- ¿Cuántas horas de trabajo cognitivo exigente aguanto realmente al día antes de que caiga mi calidad o aumenten los bloqueos?
- ¿Cuánto tiempo real pierdo por interrupciones y cambios de contexto entre tareas o proyectos?

### B. Energía y carga subjetiva
- ¿Qué tipos de tareas o proyectos me drenan la energía y cuáles me mantienen en flujo?
- ¿Conviene registrar solo energía inicial o también el cambio de energía al cerrar la sesión (drenaje vs. recarga)?
- ¿Cómo se relacionan mi nivel de energía y mi franja horaria con la sensación de avance (`fluida`, `retadora`, `pesada`, `me atoré`)?

### C. Etiquetas y taxonomía de baja fricción
- ¿Qué nivel de detalle en etiquetas permite descubrir patrones útiles sin provocar "fatiga de categorización" (demasiadas etiquetas huérfanas o inconsistentes)?
- ¿Conviene usar etiquetas libres con autocompletado, categorías fijas (p. ej. `deep-work`, `bugfix`, `reunion`, `planeacion`, `docs`), o un modelo híbrido?
- ¿Deben las etiquetas aplicarse solo a Trabajo o ser transversales a Estudio y Trabajo?

### D. Uso de IA y agentes en desarrollo: productividad vs. deuda técnica/de comprensión
- En **estudio**, delegar de más genera *deuda cognitiva* (no se consolida la memoria). En **desarrollo/trabajo**, usar agentes de IA puede multiplicar la entrega, pero introduce otros riesgos: *deuda técnica*, *código opaco* y *deuda de comprensión* (no entender el sistema que construiste).
- ¿Qué dimensiones distinguen un uso **productivo y consciente** de IA en proyectos (p. ej. arquitectura clara, pruebas, revisión activa, aprendizaje progresivo) frente a un uso **opaco o riesgoso** (aceptar cambios sin comprender ni verificar)?
- ¿Cómo debería comportarse la **gamificación / XP** en modo Trabajo para no castigar el uso inteligente de agentes ni premiar horas vacías o sobretrabajo?

---

## 3. Ejes de investigación a desarrollar *(pendiente de poblar con fuentes)*

### 3.1 Trabajo profundo vs. superficial y costo de fragmentación
- *(Por investigar: Deep Work, Attention Residue — Sophie Leroy, costos de context switching en desarrollo de software, bloques continuos vs. fragmentados.)*

### 3.2 Ritmo circadiano, energía subjetiva y carga cognitiva en trabajo de conocimiento
- *(Por investigar: cronotipos, variación circadiana del rendimiento cognitivo, fatiga por decisión, energía pre/post sesión y recuperación entre bloques.)*

### 3.3 Captura de tiempo de baja fricción y diseño de etiquetas
- *(Por investigar: taxonomías ligeras vs. folksonomías en self-tracking / personal informatics, adherencia a largo plazo, cómo evitar abandono del registro diario.)*

### 3.4 Uso de IA/agentes en ingeniería de software (productividad vs. deuda técnica y de comprensión)
- *(Por investigar: estudios empíricos sobre desarrollo asistido por IA/agentes, code churn, comprensión del código, revisión humana, delegación estratégica vs. pérdida de agencia técnica.)*

### 3.5 Gamificación ética en modo Trabajo
- *(Por investigar: métricas de hábito saludable sin incentivar horas excesivas ni penalizar automatización/productividad; separación respecto a `mastery_xp` de estudio.)*

---

## 4. Traducción a diseño de `v1.1` *(se llena al concluir la Sección 3)*

Cuando la investigación esté lista, esta sección cerrará las 4 decisiones técnicas para implementar `v1.1`:

1. **Esquema mínimo de sesión en modo `work`:** campos obligatorios, opcionales y ocultos.
2. **Modelo de etiquetas:** estructura en PostgreSQL, validación y UX de captura.
3. **Política de IA y XP en modo `work`:** cómo se registra y qué suma o no suma XP.
4. **Catálogo de visualizaciones del dashboard de Trabajo:** máximo 3–5 vistas directamente ligadas a las preguntas de la Sección 2 (aplicando Munzner, 2014).

---

## 5. Banco de referencias *(pendiente)*

*(Aquí se listarán las fuentes verificadas a medida que avancemos en la investigación.)*
