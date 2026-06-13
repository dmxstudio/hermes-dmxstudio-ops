# Roadmap y madurez

Estado honesto de cada pieza. Esto evoluciona; los cambios se registran como [decisiones](decisiones/).

## Madurez actual

| Pieza | Estado | Nota |
|---|---|---|
| Runtime Hermes + 10 perfiles + kanban | ✅ producción | autonomía manual |
| Workspace / Langfuse / n8n | ✅ operando | |
| Catálogo de roles (conocimiento) | ✅ patrón validado | 1 corrida e2e; **1 de 10** roles sembrado; sin métricas de recall aún |
| Banco de trayectorias (experiencia) | ✅ patrón validado | datos **seed**; se llena al trabajar; sin métricas aún |
| Goal Planner (wrapper) | ✅ patrón validado | wrapper seguro ~135L sobre `decompose` (no subsistema) |
| Modelos free ($0) | ✅ | runtime nex-agi/nex-n2-pro:free, Cognee nemotron:free |

## Pendiente

- **Sembrar los 9 roles restantes** — replicar el patrón de conocimiento (notas + `ingest-role.sh`).
- **Migrar los 10 SOULs al molde** — borrar relleno (Avatar/Humor/principios duplicados) y añadir el contrato de recuperación de memoria (sección "Conocimiento fundacional" del molde). Criterio de aceptación: dado un input fuera de carril o que requeriría descomposición, el agente rechaza o devuelve a triage. Validación: humana (dirección) + eval en Langfuse cuando exista el harness.
- **GEPA (entrenamiento, "mes 2")** — optimizar prompts desde el banco de trayectorias + feedback de rechazos. Arranca con masa crítica (~20 trayectorias/rol).
- **Captura de trayectorias reales** — hoy es manual al aprobar/cerrar una tarea. Mantenerla deliberada (nada automático).
- **Selección de modelo diferenciada por rol** — opcional; roles técnicos a un modelo coder, verificando tool-calling antes.

## Cómo evoluciona este repo

- Decisiones nuevas o cambios de rumbo → un ADR en [decisiones/](decisiones/) (contexto, decisión, alternativa, cuándo reconsiderar).
- Cada componente nuevo respeta las **reglas de frontera** (MCP/CLI/archivos; secretos en env; no reemplazar el runtime).
- La regla rectora no cambia: **la autonomía se gana**. Cualquier paso hacia más automatización entra con su tope y su verificación.
