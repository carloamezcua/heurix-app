# Guía de Taxonomía: Temas, `#tags`, Actividades y Notas

**Estado:** Guía viva de uso diario para Heurix (`v2.0.3+`)  
**Última actualización:** 2026-12-20  
**Propósito:** Decidir en **menos de 5 segundos** qué va en cada campo al registrar una sesión, sin crear "temas cajón" (`General`, `Overview`, `Reuniones`) ni duplicar información en varios lados.

---

## 1. La regla de oro en una sola tabla

Cada campo de Heurix responde a **una sola pregunta** distinta:

| Campo | Pregunta que responde | Ejemplo en Estudio | Ejemplo en Trabajo |
|---|---|---|---|
| **Espacio** *(Materia / Proyecto)* | ¿Cuál es el contenedor grande? | `Cálculo II`, `Ruby on Rails` | `WMS`, `Heurix` |
| **Tema / Hito** *(`topic`)* | **¿QUÉ** concepto aprendiste o entregable avanzaste? | `Derivadas parciales`, `ActiveRecord` | `Nivel-0-setup`, `Nivel-3-CSV` |
| **Actividad** *(chip fijo, 1–2)* | **¿QUÉ HICISTE** cognitivamente? | `Recuperación activa`, `Pasiva` | `Programación`, `Investigación` |
| **`#tag`** *(etiqueta libre)* | **¿EN QUÉ** formato, condición o corte transversal pasó? | `#clase`, `#udemy`, `#disperso` | `#reunion`, `#onboarding`, `#codigoamano` |
| **Nota** *(texto libre)* | ¿Qué detalle único pasó hoy y cuál es tu siguiente paso? | *"Me atoré en el paso 3; rehacer sin ver el video."* | *"Alan recomendó extraer SkuNormalizer."* |

> **Regla rápida:**  
> - **Tema / Hito** = sustantivo concreto (*qué* aprendiste o entregaste).  
> - **`#tag`** = contexto que se repite en muchos temas (*cómo / dónde / bajo qué condición*).  
> - **Sin tema específico** es completamente válido y **mucho mejor** que inventar temas genéricos como `General`, `Overview` o `Varios`.

---

## 2. La prueba de 3 preguntas: ¿`Tema` o `#tag`?

Cuando dudes, hazte estas 3 preguntas en orden:

1. **¿Tiene sentido repasarlo en 3 días (Estudio) o cerrarlo como entregable (Trabajo)?**  
   → **Sí:** es un **`Tema / Hito`**.  
   → **No:** pasa a la pregunta 2.
2. **¿Esa misma palabra te serviría en otros espacios distintos?** *(ej. `#clase`, `#reunion`, `#udemy`, `#disperso`, `#lectura`)*  
   → **Sí:** es un **`#tag`**.
3. **¿Es un "cajón" genérico como `General`, `Overview`, `Setup`, `Reuniones` o `Repaso`?**  
   → **Sí:** **NO lo crees como tema**. Déjalo **sin tema específico** (`topic = vacío`) y ponle un **`#tag`**.

---

## 3. Por qué NO poner `#tags` en otro lado

| Error común | Qué se rompe en Heurix |
|---|---|
| Crear un **Tema** llamado `General`, `Overview` o `Reuniones` | En **Estudio**, contamina el calendario de repasos **DSR** (te pide "repasar General" en 2 días). En **Trabajo**, ensucia tu lista de hitos reales y en `v2.1` llenará el grafo **Cerebro Heurix** de nodos basura sin significado. |
| Crear un **Espacio** llamado `Cursos Udemy` o `Reuniones` | Fragmenta un mismo aprendizaje o proyecto en dos cajas distintas; ya no ves el total real de tiempo dedicado a `WMS` o a `Rails`. |
| Querer agregar un **Modo** nuevo (`Clases`, `Cursos`, `Lectura`) | Multiplica pestañas, tarjetas y fricción `< 15 s`. Solo existen **2 modos estructurales** (`Estudio` = retener, `Trabajo` = producir); el formato siempre va en `#tags`. |
| Poner todo solo en **Notas** | Sirve para buscar texto, pero **no puedes filtrar ni excluir** en el Dashboard (p. ej. ver `Estudio` sin `#clase` o `Trabajo` sin `#reunion`, previsto en `HU-025`). |
| Duplicar una **Actividad** como `#tag` *(ej. `#programacion`, `#pasiva`)* | Es redundante y agrega ruido: las actividades ya tienen su propio chip y gráfica. |

---

## 4. Banco sugerido de `#tags` (pocos y estables)

No necesitas etiquetar cada sesión. Con **`0` o `1` tag** basta en la mayoría de los casos (sugerido `≤ 3`).  
Usa siempre **singular, minúsculas y una sola palabra** para no partir datos entre sinónimos (`#clase` vs. `#clases`).

### Estudio *(formato / origen)*
| `#tag` | Úsalo cuando… | NO lo confundas con… |
|---|---|---|
| `#clase` | Asistes a clase presencial/online (aunque sea pasiva). | Un tema llamado `Clase 4`. |
| `#udemy` | Ves un curso grabado en Udemy (o `#curso` si usas varias plataformas). | Crear un tema por cada video de 8 min. |
| `#video` | Videos sueltos de YouTube/charlas fuera de un curso formal. | `Pasiva` (la actividad sigue marcando que solo viste). |
| `#lectura` | Libros, artículos o documentación leída para aprender un tema. | `#investigacion` (en Trabajo usa la actividad `Investigación`). |
| `#examen` | Práctica o repaso enfocado en preparar una evaluación. | Un tema llamado `Parcial 1`. |
| `#tarea` | Entregables o ejercicios escolares asignados. | Un proyecto aparte en `Trabajo`. |

### Trabajo *(corte transversal)*
| `#tag` | Úsalo cuando… | NO lo confundas con… |
|---|---|---|
| `#reunion` | Checkpoints, revisiones con equipo/mentor o llamadas (`≥ 15 min`). | Crear un tema `Reuniones`. |
| `#onboarding` | Entender un repo, dominio o base de código por primera vez. | `Documentación` (eso es *escribir* docs). |
| `#arquitectura` | Sesiones centradas en diseño global, diagramas o estructura del sistema. | `Diseño / Planeación` (opcional si quieres filtrarlo transversalmente). |
| `#codigoamano` | Escribir lógica manualmente sin apoyarte en generación de IA. | `Nv. 0 Sin IA` (es útil si quieres aislar sesiones específicas de práctica manual). |

### Condición / registro *(opcionales — úsalos con moderación)*
| `#tag` | Úsalo cuando… |
|---|---|
| `#disperso` | Sí te sentaste a estudiar/ver un video, pero estuviste muy distraído y sentiste que no retuviste nada. |
| `#retroactivo` | Registraste la sesión después (ej. reconstruida con `git log`). |

---

## 5. Ejemplos reales resueltos

| Situación real | Espacio | Tema / Hito | Actividad (1–2) | `#tag` | Nota breve |
|---|---|---|---|---|---|
| Clase de 2 h escuchando al profe | Materia | Concepto principal *(o vacío)* | `Pasiva` | `#clase` | *"Tema cubierto; falta hacer ejercicios."* |
| Curso de Udemy viendo 2 h muy disperso | Curso / Área | Módulo grande *(no 1 video)* | `Pasiva` | `#udemy` `#disperso` | *"No retuve; rehacer con práctica corta."* |
| Leer README y arquitectura de un repo (sin escribir código) | `WMS` | `Nivel-X` *(o vacío)* | `Investigación` | `#onboarding` o `#arquitectura` | *"Entendí flujo de modelos; falta revisar tests."* |
| Checkpoint / revisión con mentor o compañero (`51 min`) | `WMS` | *(vacío)* | `Pruebas / Revisión` + `Diseño / Planeación` | `#reunion` | *"Feedback de Alan + siguientes pasos."* |
| Sesión de código reconstruida por `git log` | `WMS` | `Nivel-0-setup` | `Programación` + `Pruebas / Revisión` | `#retroactivo` *(opc.)* | *"Setup RSpec, FactoryBot y UUID."* |

---

## 6. Checklist anti-complicación

- Si dudas entre crear un tema genérico (`General`, `Overview`) o dejar **Tema vacío + `#tag`**: **deja el tema vacío y usa `#tag`**.
- Si un curso tiene 80 videos: crea **1 tema por módulo/bloque grande**, nunca 1 tema por video.
- Si se te olvida un `#tag`: **no pasa nada** — tu XP, horas, energía (`ΔE`) y DSR siguen exactos; solo afecta cuando filtras por ese `#tag`, y puedes añadirlo después desde **Sesiones**.
- Si notas que ya tienes más de **10–12 `#tags`** en uso, probablemente estás metiendo sinónimos o detalles que deberían ir en **Notas**.
