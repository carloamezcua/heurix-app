# Decisión de Rebranding e Identidad: de StudyTracker a Heurix

**Estado:** Implementada (Capas 1, 2 y 3 completadas en `HU-011`, publicadas en `main`)  
**Fecha:** 2026-12-10  
**Historias asociadas:** `HU-003` (definición en papel) y `HU-011` (aplicación por capas)  
**Nombre anterior:** StudyTracker (`studytracker-app`)  
**Nombre definitivo:** **Heurix** (`HX`)

---

## 1. Contexto y motivo del cambio

El proyecto nació enfocado en ciencia cognitiva aplicada al estudio (modelo DSR, recuperación activa, ventana óptima de repaso y agencia frente a la IA). Sin embargo, su evolución hacia `v1.1+` amplía el alcance real a un mismo techo coherente: **estudio + trabajo intelectual y desarrollo de proyectos** (foco profundo vs. superficial, fragmentación, energía, ritmo circadiano y uso productivo de IA/agentes).

Conservar el nombre **StudyTracker** genera dos problemas concretos:

1. **Fricción de uso diario:** Encasilla mentalmente la herramienta en lo escolar/académico y resulta incómodo usarla para registrar sesiones de programación, arquitectura o proyectos personales.
2. **Límite de identidad y potencial comercial:** Un nombre descriptivo y literal ("Study" + "Tracker") dificulta posicionar el producto como un instrumento de analítica cognitiva y productividad intelectual a futuro.

---

## 2. Criterios de evaluación

Para seleccionar la nueva identidad se definieron cinco criterios alineados con `HU-003`:

1. **Amplitud conceptual:** Debe abarcar tanto el aprendizaje profundo como el trabajo intelectual y la resolución de problemas técnicos, sin inclinarse en exceso hacia lo escolar.
2. **Conexión con la filosofía del producto:** Reflejar el impulso de indagar, comprender y descubrir patrones propios (*Espejo Analítico Visual* y *Personal Informatics*), no solo "contar horas".
3. **Fricción cero (pronunciación y escritura):** Fácil de leer, pronunciar, deletrear y recordar tanto en español como en inglés.
4. **Encaje estético y técnico:** Funcionar bien en la interfaz oscura (*Tokyo Night*), en siglas cortas de header y en nombres de repositorio/CLI.
5. **Potencial comercial y diferenciación (SEO):** Evitar marcas registradas, términos de franquicias de ciencia ficción o nombres demasiado saturados en buscadores.

---

## 3. Territorios explorados y finalistas evaluados

Antes de elegir un ganador se exploraron cuatro grandes líneas:

- **Conceptos antiguos de tiempo, mente y búsqueda:** *Kairos*, *Noesis*, *Specula*, *Techne*, *Aletheia*, *Zeteo*, *Gnothi*, *Quaeris*, *Mathesis*, *Thauma*.
- **Ciencia ficción y cognición aumentada:** *Memex*, *Exocortex*, *Parallax*, *Terminus*, *Noos*.
- **Instrumentos de precisión y telemetría:** *Vernier*, *Astrolab*, *Cadence*, *Meridian*.
- **Pioneros de la memoria, la curiosidad y la visualización:** *Bluma* (Zeigarnik), *Ebbing* (Ebbinghaus), *Tulving*, *Mihaly* (Csikszentmihalyi), *Vannevar* (Bush), *Engel* (Engelbart), *Marey*, *Playfair*, *Berlyne*, *Polya*, *Hypatia*.

De esta exploración quedaron **4 finalistas** con personalidades distintas:

| Candidato | Raíz / Significado | Fortalezas | Por qué no fue el elegido |
| :--- | :--- | :--- | :--- |
| **Heurix** *(Elegido)* | De *heurística* (griego εὑρίσκω: hallar, descubrir). | Une descubrimiento activo, aprendizaje y resolución de problemas técnicos. Fricción cero al leerse/escribirse en español e inglés. Estética moderna y alto potencial comercial. | — *(Ganador)* |
| **Quaeris** | Del latín *quaerere* (preguntar, indagar; raíz de *query*). | Muy elegante; conecta la curiosidad clásica con el lenguaje técnico de datos. Poco saturado. | El diptongo `ae` introduce una ligera fricción al dictarlo o escribirlo por primera vez frente a la inmediatez de **Heurix**. |
| **Gnothi** | Del griego *Gnothi seauton* ("Conócete a ti mismo"), lema fundacional de *Personal Informatics*. | Máximo encaje filosófico con el autoconocimiento basado en datos personales. | Alta fricción fonética y ortográfica (`gn` + `th`); difícil de deletrear y recomendar de boca en boca. |
| **Hypatia** | Homenaje a Hipatia de Alejandría (matemáticas, astronomía y rigor racional). | Gran narrativa histórica y calidez de marca (estilo *Claude*). | Sigue inclinando la percepción hacia lo académico; ambigüedad `y`/`i` en español y alta competencia en buscadores (SEO) frente a la figura histórica. |

---

## 4. Decisión: por qué **Heurix**

Se adopta **Heurix** (siglas de interfaz: **`HX`**) como nombre oficial del producto por cuatro razones:

1. **Captura la esencia transversal del proyecto:** La heurística es el arte de investigar, probar hipótesis y descubrir cómo resolver problemas complejos. Describe con igual precisión una sesión de recuperación activa en estudio, una sesión de ingeniería de software y el propio acto de descubrir patrones personales en tus métricas de energía y foco.
2. **Naturalidad en ambos idiomas y cero fricción:** Se pronuncia y escribe de manera intuitiva en español e inglés, funciona bien en conversación cotidiana (*"registrar una sesión en Heurix"*) y en entornos técnicos (`heurix`, `heurix-app`).
3. **Alineación estética y de producto:** Encaja de forma orgánica con una interfaz analítica sobria (*Tokyo Night*) y con la filosofía *Human-in-the-Loop* (un instrumento de descubrimiento personal, no un vigilante escolar).
4. **Proyección comercial limpia:** Es corto, distintivo, memorable y tiene mucho mejor posicionamiento potencial en buscadores y dominios que términos históricos o descriptivos genéricos.

---

## 5. Identidad base y terminología neutra de UI

- **Nombre visible:** `Heurix`
- **Siglas / Monograma:** `HX`
- **Propuesta de valor (borrador base):** *Espejo analítico para el aprendizaje profundo y el trabajo intelectual.*
- **Tono:** Sobrio, empírico, sin sermones ni gamificación punitiva (*White Hat* / *Human-in-the-Loop*).
- **Terminología adaptativa en UI** (a consolidar junto con `HU-005`):
  - En modo `study`: **Materia** → **Tema**
  - En modo `work`: **Proyecto** → **Tarea / Hito**
  - En vistas globales (`Todo`): **Espacio / Proyecto** → **Tema / Hito**

---

## 6. Plan de aplicación técnica (ver `HU-011`)

Para evitar regresiones ni refactorizaciones destructivas antes de `v1.1`, el cambio de nombre se aplicará en tres capas independientes:

1. **Capa 1 — Marca visible *(prioritaria y de bajo riesgo)*:**
   - Centralizar `APP_NAME = "Heurix"` en `app/config.py`.
   - Actualizar `<title>`, encabezado y siglas (`HX`) en `app/static/index.html`, título de FastAPI en `app/main.py`, `README.md` y documentación activa.
2. **Capa 2 — Infraestructura y repositorio *(planeada, con respaldo previo)*:**
   - Renombrar repositorio en GitHub (`heurix-app` o `heurix`), `COMPOSE_PROJECT_NAME` y recursos Docker cuando sea conveniente.
3. **Capa 3 — Nombres internos de código y BD *(opcional / diferida)*:**
   - Mantener temporalmente `study_sessions`, `StudySession` (`app/models.py`) y prefijos CSS `st-*` como nombres internos históricos; evaluar migración con Alembic solo si aporta claridad real en versiones posteriores.

---

## 7. Checklist antes de hacer público el nombre *(solo si se comercializa)*

- [ ] Verificar disponibilidad de dominio web (`.com`, `.app`, `.dev`, `.io`).
- [ ] Verificar disponibilidad de handle en GitHub y redes relevantes.
- [ ] Revisar registros de marca en la clase de software (Niza 9 / 42) antes de un lanzamiento comercial abierto.