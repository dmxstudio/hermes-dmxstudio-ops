# Decisiones (ADRs)

Por qué elegimos lo que elegimos. Cada decisión es **retable**: trae su contexto, la alternativa y cuándo reconsiderarla. Para proponer otra, abre un ADR nuevo.

---

## ADR-0001 — Hermes Agent como runtime
**Contexto.** Necesitábamos un runtime multi-agente local-first.
**Decisión.** Hermes Agent (perfiles, kanban, swarms, MCP, gateway). No se reemplaza.
**Alternativas.** CrewAI, SwarmClaw, AutoGen, ruflo — son runtimes que **competirían** con Hermes, no capas que suman.
**Cuándo reconsiderar.** Si Hermes deja de mantenerse o un runtime ofrece algo estructuralmente superior y migrable.

## ADR-0002 — Cognee como memoria (sobre Graphiti)
**Contexto.** Queríamos memoria de agentes con exploración visual, local y sin Docker.
**Decisión.** Cognee: pip, stores embebidos, UI de grafo local, MCP de primera clase.
**Alternativas.** Graphiti (excelente, MCP-ready) pero sin UI propia y con backend impráctico sin Docker en esta máquina.
**Cuándo reconsiderar.** Si tienes Docker y quieres grafo temporal, reevalúa Graphiti.

## ADR-0003 — Selección de modelo por rol, no router automático
**Contexto.** ruflo promete un router que elige el modelo por tarea.
**Decisión.** Asignación **determinista por perfil** (bloque `model:` nativo de Hermes).
**Razón.** Un router automático es una decisión autónoma opaca; en free tier la optimización de costo es nula.
**Cuándo reconsiderar.** Si pasas a modelos de pago con costos muy dispares y el ruteo por costo se vuelve material — aun así, preferir reglas explícitas.

## ADR-0004 — Autonomía manual por defecto
**Contexto.** Un dispatcher autónomo + auto-descomposición sin tope quemó tokens (ver lecciones).
**Decisión.** `dispatch_in_gateway: false`, `auto_decompose: false`, `max_in_progress_per_profile: 1`. La autonomía sube por incrementos verificados.
**Cuándo reconsiderar.** Cuando haya topes duros, presupuesto de tokens con alerta, y observabilidad en vivo — y aun así, gradual.

## ADR-0005 — Envolver `decompose`, no construir un Goal Planner
**Contexto.** Queríamos descomposición de metas con humano en el árbol.
**Decisión.** Usar el `kanban decompose` nativo + una capa fina (`goal-plan.py`): pre-flight, sin `--all`, bloquear hijos, dibujar árbol.
**Alternativa.** Un subsistema planificador propio — redundante con el motor nativo.
**Cuándo reconsiderar.** Si necesitas planificación más rica (A*, replanning) que el decomposer nativo no da.

## ADR-0006 — Modelos free vía OpenRouter ($0)
**Contexto.** Operar sin costo recurrente.
**Decisión.** OpenRouter + modelos free con tool-calling (runtime: nex-n2-pro:free; Cognee: nemotron:free).
**Caveat.** Free implica límites de tasa y fiabilidad variable de tool-calling — se verifica por modelo.
**Cuándo reconsiderar.** Si la fiabilidad/limites bloquean el trabajo, mover roles críticos a un modelo de pago.

## Herramientas evaluadas y descartadas
- **Dify** — requiere Docker + brew. Descartada en esta máquina.
- **Flowise** — su `engines` excluye Node 22.
- **Plane/Vikunja/Focalboard** — duplican el kanban nativo.
- **CrewAI / SwarmClaw** — runtimes que compiten con Hermes.
- **ruflo** — fuente de ideas (catálogo de roles, banco de trayectorias, goal planner), pero atado a Claude Code y auditado como derrochador de tokens; minado, no adoptado.
- **Langflow / n8n** — pasan el constraint; n8n se adoptó solo para **bordes** (no orquestación).
