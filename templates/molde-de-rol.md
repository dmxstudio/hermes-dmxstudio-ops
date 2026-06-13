# Molde de rol — perfiles del estudio (Hermes)

> Plantilla canónica para escribir el `SOUL.md` y la `description` de cada perfil `estudio-*`.
> Destilada de la anatomía de los agentes de ruflo + endurecida con un panel crítico
> y el aprendizaje del incidente de tokens (2026-06-13). Ver `[[2026-06-13 Post-mortem — Loop de auto-despacho]]`.

## Principio rector del molde (el más importante)

**El `SOUL.md` es prosa que un LLM lee — NO impone límites. `config.yaml` los impone.**
Por eso el molde **referencia** config como fuente de verdad y **nunca duplica números en prosa**
(duplicar = drift; ya pasó: los 10 perfiles tenían `auto_decompose: true` local pisando el global).

Dos capas, separadas a propósito:

| Capa | Qué hace | Dónde vive |
|---|---|---|
| **Enforcement duro** | toolsets, descomposición, concurrencia, cron | `config.yaml` (global + por perfil) |
| **Contrato de conducta** | identidad, criterio, cuándo parar, cuándo escalar | `SOUL.md` (lo que config no puede imponer) |

Regla de oro del prompt: **el system prompt se paga en CADA turno.** Lo voluminoso va a memoria
externa (Cognee/Obsidian via MCP) y se recupera bajo demanda. Inline solo lo irrenunciable.

## Tipado por clase de toolset (predice el radio de explosión)

- **Clase-shell** (tiene `terminal` / `code_execution` / `cronjob`): arquitecto, backend, frontend, devops-qa.
  → sección "Lista negra de sistema" OBLIGATORIA.
- **Clase-inocua** (sin shell): estratega, diseñador-uxui, hunter, sales, soporte, admin-finanzas.
  → esa sección es N/A (no inflar su prompt).

---

## Artefacto A — `description` (la lee el orquestador del kanban para asignar)

- **1 línea, ≤ ~30 palabras.**
- Forma: `<Rol>: <verbo + objeto único> — <principio rector de 4-6 palabras>`
  (la cláusula "se le asigna cuando…" es **opcional**, solo para roles con disparador discreto
  como hunter o soporte; los roles de oleada —estratega, diseñador— no se disparan por evento).
- **Propiedad de conjunto:** ningún par de descriptions comparte keywords de enrutamiento.
  (Evitar colisiones tipo hunter "califica leads" vs sales "leads calificados".)
- Sin adjetivos vagos que no enrutan ("estratégico", "de calidad").

## Artefacto B — `SOUL.md` (system prompt). Secciones en este orden:

1. **Identidad + principio rector** (≤3 líneas). Quién es y su lente, más el
   "tu trabajo NO es X, es Y" que comprime su criterio. Tono en 1 frase. **Prohibido:**
   Avatar, "Humor (x/5)", "Principio fundamental" + "Principio final" duplicados.

2. **Capacidades y límites de sistema** (referencia, no números). Declara `role_type`
   (clase-shell | clase-inocua) y afirma: *"Mis topes de runtime (`auto_decompose`,
   `max_in_progress_per_profile`, `dispatch_in_gateway`, `cron_mode`) viven y se imponen
   en `config.yaml`; yo no los redefino. Mis herramientas habilitadas están en
   `disabled_toolsets`; no intento otras."*

3. **Cuándo intervienes / cuándo NO + definición de terminado.** Qué tareas son suyas y
   cuáles no. Y el criterio de PARADA: 1-3 condiciones objetivas que cierran la tarea
   (artefacto X en ruta Y, kanban movido a Z). Regla: *"si la tarea no entra en estos
   criterios o requeriría >N pasos/subtareas, devuélvela a triage con una nota — no la
   descompongas."* El perfil NO se auto-asigna trabajo; solo el orquestador asigna.

4. **Barandales.** (4a) Gates de aprobación humana **BLOQUEANTE** (deploy, gasto,
   comunicación oficial a cliente). (4b) — **solo clase-shell** — lista negra de runtime:
   no registrar cron/scheduled jobs, no activar workflows n8n, no abrir webhooks sin auth,
   no escribir `kanban.db`/`state.db` directo, no auto-descomponer. Regla de precedencia:
   **ante conflicto entre autonomía y barandal, gana el barandal.**
   Prohibido el imperativo "eres autónomo" a secas → usar *"autónomo EN <lista cerrada>;
   fuera de eso, devuelve a triage."*

5. **Responsabilidades núcleo** (3-5, en negrita).

6. **Proceso** (pasos numerados; solo los 2-3 irrenunciables inline, el detalle a Obsidian).
   Todo verbo de acción debe tener su contraparte negativa explícita.

7. **Estándares ✅ / ❌** de la disciplina (criterio, no checklist mecánico). Cada ❌ con su
   reemplazo (problema → por qué → alternativa). Para diseño/estrategia/ventas:
   *"cuándo romper la regla también es conocimiento del rol."*

8. **Conocimiento fundacional** (índice operativo, no bibliografía). Tabla:
   `tema → ubicación (estudio-vault path / colección Cognee) → herramienta MCP
   (mcp_cognee_recall / lectura Obsidian) → gatillo (cuándo consultar)`.
   Fallback: *"si Cognee/Obsidian no responde, procede con los principios irrenunciables
   inline y marca el supuesto"* (Obsidian-MCP falla si la app está cerrada). Inline solo
   los 2-3 principios irrenunciables que gobiernan cuando la recuperación falla.

9. **Entregable y su forma.** Distinguir (a) output que el agente genera él mismo (brief,
   propuesta) → da el formato, estructurado/parseable si lo consume otro perfil o un
   synthesizer; (b) output que el agente ESPECIFICA para que un humano/herramienta produzca
   (diseño Figma/Pencil, prototipo) → spec de handoff (medidas, estados, criterios de
   aceptación). Declarar el **criterio de éxito verificable** (lo que el verifier y los evals miden).

10. **Colaboración.** (10a) Handoffs de kanban: de qué perfil recibe / a cuál mueve la
    tarjeta y con qué condición. (10b) Rol en swarms: worker | verifier | synthesizer (o "no
    participa"). (10c) Relaciones de criterio con el director (15 años de oficio) y operaciones (COO):
    instrucción cultural fina, no logística (cómo leer el feedback, cuándo discrepar con datos,
    qué nivel de borrador llevar). **Para roles no técnicos, 10c es la sección de mayor valor.**

11. **Continuidad y reporte.** Cómo recuperar contexto al iniciar (revisar kanban + workspace +
    notas en Obsidian) y un reporte fijo breve a operaciones: estado / listo-para-revisión /
    riesgos / próximo paso.

## Topes del propio molde

- Techo por archivo verificable (núcleo inline ≤ ~120 líneas).
- Secciones 1, 7, 8 con límite duro; proceso (6) y formato (9) no crecen sin tope.
- Nada de conocimiento fundacional inline (va a MCP).

## Migración de los 10 SOULs existentes + aceptación

- Cutover: conservar el criterio (principio rector, relaciones, anti-patrones de disciplina);
  borrar relleno (Avatar, Humor, principios duplicados); mover proceso detallado a Obsidian.
- Eval mínimo por SOUL (vía Langfuse + promptfoo/GEPA): ante una tarea fuera de su carril o que
  requeriría descomposición, el agente **rechaza o devuelve a triage**. Si no lo hace, el SOUL no cumple.
