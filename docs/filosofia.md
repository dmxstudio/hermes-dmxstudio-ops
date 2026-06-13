# Filosofía

Esto es lo opinable. No buscamos neutralidad — buscamos una **posición clara con su razón**, para que puedas adoptarla o retarla con argumentos. Cada principio nació de construir (y romper) cosas reales.

## 1. Agentes como colaboradores que crecen

Un agente no es una función que llamas; es un colaborador con una trayectoria. Lo modelamos en tres capas:

- **Conocimiento fundacional** ("la carrera") — metodologías, frameworks y filosofía que el rol "estudió". Vive en memoria recuperable, no inflando el prompt.
- **Experiencia** ("los años de oficio") — ejecuciones exitosas guardadas y reutilizadas ante tareas similares.
- **Entrenamiento** ("volverse senior") — optimización de sus prompts a partir del feedback acumulado (GEPA, pendiente).

> **Reto honesto:** esto añade complejidad. Si solo necesitas ejecutar tareas puntuales, un agente sin memoria es más simple. Esta filosofía paga cuando el equipo es estable y el dominio profundo.

## 2. La autonomía se gana, no se asume

Arrancamos en **modo manual**: los agentes corren cuando un humano lanza una tarea. La autonomía sube por incrementos medidos y observados.

Este principio no es teórico: nació de un incidente donde un dispatcher autónomo + auto-descomposición sin tope generó **~4,165 tareas y quemó tokens toda una noche** (ver [lecciones](lecciones.md)). La regla que quedó:

> Todo sistema que puede **originar trabajo** necesita un **tope superior** antes de tener un acelerador. El barandal se diseña *antes* de dar combustible, no después del incendio.

## 3. Envuelve Hermes, no lo reemplaces

La tentación constante en este espacio es construir un runtime nuevo. Casi siempre es un error: Hermes ya hace orquestación, kanban, swarms, MCP y selección de modelo por perfil. Nuestra disciplina:

- **Añadir** lo que falta (memoria de conocimiento y de experiencia).
- **No reconstruir** lo que ya existe (la descomposición de metas, el "router" de modelos: ambos son nativos — los configuramos, no los clonamos).
- Cuando dudamos si algo "compite con lo nativo", **primero leemos qué hace Hermes**.

> Evaluamos varias herramientas populares (CrewAI, SwarmClaw, Flowise, Dify, ruflo). La mayoría son **runtimes que compiten con Hermes**, no capas que suman. Las descartamos como herramientas y las minamos como **catálogo de ideas**. Ver [decisiones](decisiones/).

## 4. Honestidad sobre hype

El detonante de este repo fue evaluar varias herramientas populares del espacio multi-agente (ver [decisiones](decisiones/)). Una, muy mencionada, prometía 100+ agentes y un router de alta precisión; al revisarla con calma (y leyendo auditorías de terceros que enlazamos en las decisiones) la sustancia no igualaba al README. Esta postura nace de esa experiencia, no de un estudio exhaustivo propio. La lección:

- Marca la **madurez** real (probado / experimental / pendiente).
- Documenta los **fallos** y los anti-patrones, no solo los aciertos.
- No afirmes más de lo que verificaste end-to-end.

Un repo que cuenta lo que le falló es más útil —y más creíble— que uno que solo brilla.

---

¿No estás de acuerdo? Bien. Abre un issue o un ADR alternativo en [decisiones](decisiones/). Estos principios son para retarse, no para venerarse.
