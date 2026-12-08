# Decisión de arquitectura: consolidar StudyTracker

**Estado:** propuesta de dirección
**Fecha de evaluación:** 2026-12-08
**Repositorios evaluados:** `carloamezcua/studytracker-app` (`main`, v1.0.0 descrita en su README) y `carloamezcua/study-tracker` (`main`, README v3.2).

Este documento conserva la comparación, la decisión recomendada y el inventario funcional que conviene rescatar. Es una evaluación estructural basada en los archivos y la documentación visibles en esas ramas; **no es una auditoría exhaustiva ni una certificación de ausencia de defectos**.

## Decisión recomendada

Usar **`studytracker-app` como único proyecto canónico para seguir desarrollando**. Su dominio separado, contratos API, modelos relacionales y pruebas dan una base más mantenible para cambios futuros que la aplicación local-first del otro repositorio.

La decisión no significa que `study-tracker` sea una mala aplicación. Tiene una experiencia local más inmediata y un conjunto de análisis cognitivos que merece conservarse. La estrategia es trasladar esas ideas y funciones de forma selectiva, adaptándolas al dominio y almacenamiento del proyecto canónico, no mantener dos implementaciones paralelas ni copiar su servidor y persistencia CSV.

Para uso estrictamente personal en una sola PC, `study-tracker` puede seguir siendo más rápido de arrancar. La elección de `studytracker-app` prioriza **mantenibilidad y evolución** sobre la mínima fricción inicial: requiere Docker Compose y PostgreSQL.

## Qué aporta `study-tracker`

### Fortalezas que vale la pena conservar

- **Flujo local-first:** el servidor Node.js usa módulos nativos y no requiere paquetes externos; también ofrece modo de navegador con File System Access API.
- **Datos portables:** historial CSV UTF-8 con BOM, formato legible y respaldos diarios en el modo servidor.
- **Compatibilidad histórica:** lectura y migración de esquemas CSV de 18 y 20 columnas al esquema documentado de 22 columnas.
- **Analítica amplia:** progresión y constancia, mapa de calor por día y franja horaria, análisis de IA, deuda cognitiva, subtemas e inspector multidimensional.
- **Captura cognitiva más detallada:** intención de uso de IA, modalidad efectiva de procesamiento y práctica bloqueada/intercalada.
- **Experiencia de usuario:** interfaz bilingüe, ayudas contextuales, captura en etapas y visualizaciones interactivas.

### Costos y límites observados

- `js/domain/metrics.js` concentra más de 2.200 líneas: reglas de dominio, migraciones de valores, KPIs, agregaciones analíticas y textos de ayuda. La concentración dificulta aislar cambios y probarlos.
- `js/services/excel-sync.js` concentra cerca de 600 líneas de serialización/parsing CSV, migración, sincronización con servidor y acceso a archivos del navegador.
- `package.json` solo declara el comando de inicio; no se encontró una suite de pruebas automatizadas ni comandos de lint/build. La lógica analítica puede cambiar sin una red de regresión visible.
- La persistencia principal depende de LocalStorage/CSV y del flujo de sincronización local. Es práctica para una persona y un equipo, pero no ofrece por sí sola el modelo relacional ni la API estructurada del proyecto canónico.
- El README describe v3.2, mientras `package.json` declara versión 2.0.0. Hay que reconciliar el versionado si se conserva código o se publica una versión derivada.

## Por qué `studytracker-app` es la base

- `app/domain.py` contiene reglas de negocio puras y no depende del framework; es una ubicación adecuada para las fórmulas que deban compartir API y analítica.
- Persistencia, contratos y transporte están separados en `app/models.py`, `app/schemas.py` y `app/routers/`.
- PostgreSQL modela explícitamente materias, temas, sesiones y temas aplicados; la API ofrece operaciones CRUD, analítica y exportación CSV.
- Hay cobertura unitaria del dominio y pruebas de integración de API. La estructura reportada/documentada incluye 40 casos unitarios y 7 pruebas de integración.
- Docker Compose permite reproducir la aplicación y PostgreSQL como servicios separados.

Estas ventajas lo hacen **más preparado para crecer en mantenibilidad y funcionalidad**. No implican que la configuración actual escale horizontalmente sin cambios: Compose es una configuración de despliegue sencilla, no una plataforma de autoscaling.

## Funciones e información de `study-tracker` que conviene recuperar

No trasladar todo el dashboard de una sola vez. Primero conservar los datos que permiten calcular nuevas métricas y luego añadir visualizaciones según su utilidad real.

### Campos cognitivos y taxonomías

El esquema CSV v3.2 documenta 22 columnas, con estos cuatro campos añadidos al esquema anterior:

| Campo | Valores documentados en `study-tracker` | Adaptación propuesta |
|---|---|---|
| `Estructura_Practica` | `Bloqueado`, `Intercalado` | Campo opcional de sesión, con `Bloqueado` como valor inicial si se mantiene esa semántica. |
| `Modo_Diseno_IA` | `Sin_IA`, `Tutor_Andamiaje`, `Co_Disenador`, `Generacion_Automatica`, `Evaluador_Socratico` | Registrar el rol/intención de IA, separado del porcentaje de uso y del resultado observado. |
| `Modalidad_Procesamiento_Efectiva` | `Extraccion_Esforzada`, `Reconocimiento_Fluido`, `Copia_Pasiva` | Registrar cómo se procesó la información durante la sesión. |
| `Friccion_Discriminacion_Intercalada` | `Sin_Friccion`, `Friccion_Productiva`, `Confusion_Excesiva` | Usarlo cuando la práctica sea intercalada; definir explícitamente cuándo aplica y cómo afecta XP. |

El README también describe cuatro estrategias planificadas —`Recuperacion_Activa`, `Construccion_Generativa`, `Consumo_Receptivo`, `Delegacion_Ejecutiva`— y seis tipos históricos de actividad. Antes de implementarlas, hay que decidir si son dimensiones separadas: no sobrecargar un único campo `Tipo_Actividad` con dos conceptos distintos.

### Analítica a priorizar

1. Deuda cognitiva y brecha entre uso/intención de IA y modalidad efectiva.
2. Práctica intercalada frente a bloqueada y fricción asociada.
3. Mapa de calor circadiano, constancia y progresión temporal.
4. Análisis por subtema e inspector multidimensional.
5. Internacionalización y ayudas contextuales del formulario, si mejoran la captura diaria.

Las fórmulas se deben reimplementar o adaptar en `app/domain.py` y probarse allí; no se deben mantener cálculos distintos en JavaScript y Python. La UI debe presentar resultados del backend o consumir contratos analíticos explícitos.

## Deuda técnica identificada en `studytracker-app`

Los siguientes puntos se observaron en la estructura y el código de `main`. Son riesgos de mantenimiento, no necesariamente fallos actuales.

| Hallazgo | Riesgo | Acción recomendada |
|---|---|---|
| `app/routers/sessions.py` tiene alrededor de 839 líneas y contiene validación/orquestación, derivación de métricas, construcción de respuestas, filtros y endpoints. | Cambios de persistencia, reglas y API quedan acoplados; el archivo se vuelve difícil de revisar. | Extraer servicios de sesión y consultas/repositorios. Mantener en el router autenticación/dependencias HTTP, códigos de estado y conversión de contratos. |
| `app/routers/analytics.py` tiene alrededor de 426 líneas y agrega las métricas de `/summary`. | Crece el costo de probar y modificar agregaciones; los endpoints pueden acumular lógica de dominio. | Mover agregaciones a un servicio analítico o consultas dedicadas, con funciones testeables y esquemas de salida estables. |
| `app/main.py` llama `Base.metadata.create_all()` durante el inicio; no se encontró configuración o historial de migraciones Alembic en el árbol revisado. | `create_all` crea tablas ausentes, pero no es un mecanismo suficiente para evolucionar con seguridad tablas ya existentes. | Incorporar Alembic antes de cambios de esquema; versionar migraciones, probar upgrade desde una base existente y evitar depender de `create_all` para actualizar instalaciones. |
| Las pruebas cubren reglas puras y flujos API importantes, pero la expansión de CSV, nuevas dimensiones y analítica puede dejar huecos si solo se prueban casos felices. | Regresiones en importación, duplicados, valores históricos y límites de métricas. | Añadir pruebas focalizadas para compatibilidad CSV, importación idempotente, límites de XP, nuevos campos y resultados analíticos. Mantener la suite de dominio independiente de PostgreSQL. |
| Docker Compose ofrece app + PostgreSQL para un despliegue sencillo, pero no configura por sí solo escalado horizontal ni operación multiusuario. | Confundir portabilidad del contenedor con escalabilidad/seguridad de producción. | Para el uso personal actual, mantenerlo simple. Antes de abrirlo a otros usuarios o exponerlo fuera de la máquina/red de confianza, diseñar autenticación, permisos, copias/restauración y despliegue apropiado. |

## Ruta segura de consolidación

1. **Conservar una copia inmutable** del CSV personal, si existe, y de sus respaldos antes de cualquier migración. El repositorio de código y los datos locales ignorados por Git son cosas distintas.
2. **Definir el modelo canónico** en los esquemas Pydantic y modelos SQLAlchemy. Separar dimensiones que hoy puedan compartir nombres ambiguos.
3. **Añadir migraciones de base de datos** antes de agregar columnas o cambiar restricciones.
4. **Implementar importación CSV con vista previa y validación**, compatible con 18, 20 y 22 columnas; informar filas rechazadas y conflictos, y permitir reintentar sin duplicar registros.
5. **Portar una dimensión cada vez**, empezando por los campos cognitivos y pruebas de normalización/migración; después calcular analítica y finalmente añadir gráficos.
6. **Comparar resultados** con ejemplos representativos del CSV antiguo y verificar que las métricas nuevas coincidan con reglas acordadas.
7. **Retirar el segundo repositorio solo después de comprobar** que los datos, fórmulas que se quieran conservar, definiciones de campos y comportamiento prioritario ya están migrados y respaldados.

## Límite importante antes de borrar el otro repositorio

Este documento conserva la **decisión, inventario de funciones y plan**, pero no copia el código fuente, las fórmulas completas, los datos ignorados por Git ni los respaldos locales de `study-tracker`. No borrar ese repositorio ni sus datos hasta migrar explícitamente lo que se decida conservar y verificar una copia restaurable. Si se elimina antes, este documento no basta para reconstruir toda su implementación.
