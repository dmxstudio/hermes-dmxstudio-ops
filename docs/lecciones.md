# Lecciones y anti-patrones

Lo que nos mordió, documentado a propósito. Si vas a montar esto, estas son las trampas que ya pagamos por ti.

## El incidente: el dispatcher autónomo que se comió los tokens

**Qué pasó.** El gateway traía activada la autodispatch del kanban (`dispatch_in_gateway: true`) + autodescomposición (`auto_decompose: true`) + sin tope de concurrencia (`max_in_progress_per_profile: null`). En cuanto los perfiles tuvieron descripción y hubo tareas, el sistema empezó a trabajar solo: cada tarea se descomponía en subtareas → se despachaba → se volvía a descomponer. En una noche: **~4,165 tareas** (3,852 en triage), escrituras concurrentes que corrompieron la SQLite, y consumo de tokens hasta que se desactivó la API manualmente.

**Causa raíz.** Ninguna pieza es peligrosa sola. La **combinación sin tope superior** es exponencial. Y la autonomía agresiva estaba *activada por defecto*, no elegida.

**Fix (config segura, global Y por-perfil):**
```yaml
kanban:
  dispatch_in_gateway: false
  auto_decompose: false
  max_in_progress_per_profile: 1
  failure_limit: 2
```

## Anti-patrón #1: la config por-perfil sobrescribe la global (drift silencioso)

Endurecer la config **global** no basta. Cada `~/.hermes/profiles/<perfil>/config.yaml` tiene su propia copia (el default viejo de Hermes, copiado al crear el perfil) que **sobrescribe** la global. Nos mordió **tres veces**: con `auto_decompose`, con `dispatch_in_gateway`, y con el `model` (los 10 perfiles apuntaban a un proveedor muerto sin que estallara, porque solo el perfil `default` se había usado).

> **Regla:** al cambiar autonomía o modelo, toca la global **y** los N perfiles. Verifica con un barrido por todos los `config.yaml`.

## Anti-patrón #2: `--triage` NO es inerte

`hermes kanban create --triage` parece "dejar la tarea en espera", pero el `help` dice: *"a specifier will flesh out the spec and promote to todo"*. Triage es la **bandeja de entrada** del `triage_specifier` y el `kanban_decomposer`; `decompose --all` / `specify --all` barren toda la columna. Sembrar tareas en triage = entregarlas al pipeline que explotó.

> **Regla:** para dejar tareas inertes a revisión humana —sobre todo al descomponer una meta o crear varias—, usa `--initial-status blocked`, no `--triage`.
>
> **Matiz:** un único item entrando a triage para ruteo humano (p.ej. un lead nuevo desde n8n) es el uso *previsto* de triage, y es seguro **mientras la autodispatch esté apagada**. El peligro es el triage en **bloque** (decompose `--all`, o decenas de tareas) que alimenta el pipeline automático. Por eso el script de leads usa triage, pero el Goal Planner usa `blocked`.

## Anti-patrón #3: no construyas un router; configura el modelo por perfil

Hermes ya elige modelo por agente (bloque `model:` por perfil). Un router automático que elige modelo por tarea (estilo "X% de acierto") es **otra decisión autónoma opaca** —y en free tier la optimización de costo es nula ($0). Preferimos **asignación determinista por rol**, verificando el tool-calling de cada modelo antes de asignarlo.

## Gotchas operativos

- **Cognee CLI escribe a otro grafo si no exportas su `.env`.** `cognee-cli` no lee `~/estudio-cognee/.env` solo; sin `set -a; source .env; set +a` escribe al grafo default del venv y el agente nunca ve los datos. Los scripts de ingesta lo hacen por ti.
- **Recuperación en Cognee: el query type importa.** `--query-type CHUNKS` para recuperar la nota real (experiencia); `GRAPH_COMPLETION` para sintetizar una respuesta (conocimiento). GRAPH_COMPLETION puede sangrar entre datasets; CHUNKS respeta la isolación. El flag es `--query-type`, no `--search-type`.
- **El oneshot `hermes -z` no carga MCPs lentos.** Solo registra los rápidos (binarios); Cognee/n8n/Obsidian (Python/Node, ~8s de arranque) no alcanzan a registrarse. Prueba el path agente→MCP en el **workspace** (gateway con MCP caliente), no en oneshot.
- **El MCP de Obsidian falla si la app está cerrada.** Déjala como login item; usa Cognee como vía primaria de memoria y Obsidian como fallback de lectura.
- **Modelos free y tool-calling.** Que OpenRouter declare `tools` soportado no garantiza fiabilidad real. Verifica con una tool nativa (`echo`) y luego con MCP en el workspace antes de confiar un rol a un modelo nuevo.
- **`$(hermes ...)` en zsh** puede fallar con *"failed to change group ID"*; corre hermes directo, no en command-substitution.
- **PGlite y Cognee son mono-proceso sensibles.** Coordina: no corras el CLI de ingesta y el MCP sobre el mismo grafo a la vez; para el dev server antes de scripts que tocan la DB.
