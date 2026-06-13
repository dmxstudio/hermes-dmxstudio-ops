# Arquitectura

El mapa de qué hace cada pieza, y —lo importante— **qué es nativo de Hermes vs qué añadimos nosotros**. La disciplina (principio 3) es añadir solo lo que falta.

![Arquitectura del stack](arquitectura.svg)

## Vista de capas (versión texto)

```
                 Tú + dirección y operaciones
                 metas · retro · decisiones
                          │
   ┌──────────┬───────────┼───────────┬───────────┐
 Workspace    n8n      Langfuse    Obsidian        │   ← capas visuales (adoptadas)
 misión     automat.   traces/     notas/canvas    │
 control                evals                       │
   └──────────┴───────────┼───────────┴───────────┘
                          │
   ┌──────────────────────┴───────────────────────┐
   │  Hermes Agent — runtime y orquestador (nativo)│
   │  perfiles · swarms · observer hooks · kanban  │
   └──────────────────────┬───────────────────────┘
              ┌───────────┴───────────┐
          Cognee (MCP)            (GEPA, mes 2)
       conocimiento + experiencia    entrena
```

## Qué es nativo vs añadido

| Capacidad | Origen | Nota |
|---|---|---|
| Perfiles (un agente c/u) | **Hermes nativo** | description usada por el orquestador para asignar |
| Kanban con dependencias, swarms | **Hermes nativo** | dispatcher, decompose, specify |
| Selección de modelo por agente | **Hermes nativo** | bloque `model:` por perfil — NO un router automático |
| Descomposición de metas | **Hermes nativo** | `kanban decompose` (lo envolvemos, no lo reconstruimos) |
| MCP cliente/servidor, cron, gateway | **Hermes nativo** | |
| Memoria de conocimiento por rol | **Añadido** (Cognee) | "la carrera" |
| Memoria de experiencia | **Añadido** (Cognee) | trayectorias |
| Misión control visual | **Añadido** (hermes-workspace) | |
| Observabilidad | **Añadido** (Langfuse) | |
| Automatización de bordes | **Añadido** (n8n) | triggers entrada/salida, no orquestación |

## Componentes añadidos (detalle)

### Catálogo de roles / conocimiento fundacional
Notas markdown editables (`templates/conocimiento/`) → ingestadas a un **dataset Cognee aislado por rol** (`estudio_<rol>`) → el SOUL del perfil las recupera con `mcp_cognee_search`. Recuperación: `GRAPH_COMPLETION` (sintetiza una respuesta).

### Banco de trayectorias / experiencia
Notas de ejecuciones **exitosas** (`templates/trayectorias/`) → dataset `estudio_trayectorias` → recall ante una tarea nueva. Recuperación: **`CHUNKS`** (devuelve la nota real para leer el enfoque — no `GRAPH_COMPLETION`). Es también el dataset de entrenamiento de GEPA.

### Goal Planner (wrapper seguro sobre `decompose`)
NO reconstruye la descomposición. `scripts/goal-plan.py` añade lo que `kanban decompose` no trae: pre-flight de seguridad (verifica autonomía apagada), prohíbe `--all`, bloquea los hijos despachables (congela el plan), y dibuja el árbol en Mermaid para revisión humana. Promoción y rollback: manuales.

## Reglas de frontera

- El runtime no se reemplaza: todo lo añadido se conecta por **MCP, CLI o lectura de archivos**.
- Los secretos viven en `env`/`.env` local, **nunca** en el repo ni en prompts.
- La config **por-perfil sobrescribe la global** — al cambiar modelo o autonomía hay que tocar ambos (ver [lecciones](lecciones.md)).
- n8n maneja **bordes** (lo que entra y sale del estudio), nunca orquestación de agentes (eso es de Hermes).
