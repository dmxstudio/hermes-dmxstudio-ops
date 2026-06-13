# hermes-dmxstudio-ops

> Operación de un **equipo de agentes** para un estudio de diseño y desarrollo de productos digitales, construida **sobre [Hermes Agent](https://github.com/NousResearch/hermes-agent)**. Local-first, sin Docker, ejecutable a **$0** con modelos free, y —a propósito— **honesta sobre lo que falló**.

No es otra plataforma multi-agente que promete 100+ agentes y un router mágico. Es el registro de cómo un estudio real montó agentes-colaboradores: qué adoptamos, qué construimos, **qué nos explotó** y cómo quedó. Adóptala o rétala.

![Arquitectura del stack de agentes sobre Hermes](docs/arquitectura.svg)

## Idea en una frase

Hermes es el runtime (perfiles, kanban, swarms). Nosotros le añadimos **solo lo que le falta** para que los agentes sean colaboradores que crecen: memoria de conocimiento (la "carrera"), memoria de experiencia (los "años de oficio") y un planificador de metas con barandas. Todo lo visual se apoya en herramientas que ya existen.

## Principios (ver [docs/filosofia.md](docs/filosofia.md))

1. **Agentes como colaboradores que crecen** — conocimiento + experiencia + entrenamiento.
2. **La autonomía se gana, no se asume** — nació de un incidente real (ver lecciones).
3. **Envuelve Hermes, no lo reemplaces** — añade lo que falta, no reconstruyas lo que ya hace.
4. **Honestidad sobre hype** — madurez marcada, fallos documentados.

## El stack

| Capa | Herramienta | Rol |
|---|---|---|
| Runtime / orquestador | Hermes Agent | perfiles, kanban, swarms, MCP |
| Misión control (visual) | hermes-workspace | tablero, operaciones, costos |
| Observabilidad | Langfuse (free) | traces, prompts, evals |
| Memoria de conocimiento | Cognee (MCP) | "la carrera" de cada rol |
| Memoria de experiencia | Cognee (MCP) | trayectorias reutilizables |
| Conocimiento documental | Obsidian (MCP) | cerebro editable del estudio |
| Automatización de bordes | n8n | triggers de entrada/salida |
| LLM | OpenRouter (free tier, rate limits) | $0 + fallback de pago opcional |

## Estado de madurez (honesto)

| Componente | Estado |
|---|---|
| Runtime + 10 perfiles + kanban | ✅ producción |
| Memoria de conocimiento (Catálogo de roles) | ✅ patrón validado (1 corrida e2e; 1 de 10 roles sembrado) |
| Memoria de experiencia (Banco de trayectorias) | ✅ patrón validado (datos seed; sin métricas aún) |
| Goal Planner (wrapper seguro sobre `decompose`) | ✅ patrón validado (wrapper seguro ~135L, no subsistema) |
| Observabilidad / workspace / n8n | ✅ operando |
| Entrenamiento automático (GEPA) | ⏳ pendiente (mes 2) |
| Selección de modelo por rol diferenciada | ⏳ opcional, documentada |

## Estructura

```
docs/arquitectura.md   el mapa: componentes, qué es nativo vs añadido
docs/filosofia.md      los principios — el corazón (adoptar o retar)
docs/decisiones/       ADRs: por qué cada elección + alternativa
docs/lecciones.md      postmortems y gotchas — lo que nos mordió
docs/runbook.md        instalación por fases + verificación + troubleshooting
docs/roadmap.md        hecho / experimental / pendiente
scripts/               ingest-role, ingest-trajectories, goal-plan, kanban_create_safe
templates/             molde de rol, formato de conocimiento y de trayectoria
```

## Empezar

Lee [docs/filosofia.md](docs/filosofia.md) para el porqué, luego [docs/runbook.md](docs/runbook.md) para montarlo. Las decisiones discutibles están en [docs/decisiones/](docs/decisiones/) — rétalas.

## Requisitos

macOS (probado), **sin Docker ni Homebrew**, Node 22 + npm + git, Python 3.11. Una key de OpenRouter (para modelos free) y, opcional, cuenta gratis de Langfuse.

## Licencia

MIT.
