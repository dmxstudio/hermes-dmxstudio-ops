# Runbook — instalación por fases

Para replicar la operación en una máquina nueva. **macOS, sin Docker ni Homebrew.** Cada fase termina con una **verificación**; no avances si no pasa.

> Las rutas (`~/estudio-cognee`, `~/estudio-vault`, nombres de roles) son convención de este estudio — ajústalas a la tuya, pero mantén la coherencia entre scripts, config y notas.

## Prerrequisitos (verifica antes de empezar)

```bash
node --version     # ≥ 22
python3 --version  # ≥ 3.11
git --version
npm --version
```
Necesitas una key de **OpenRouter** (modelos free) y, opcional, cuenta gratis de **Langfuse**.

## Mapa de directorios y secretos (clave — léelo primero)

Hay **dos** archivos `.env` con propósitos distintos; no se heredan, los scripts exportan el de Cognee a mano:

```
~/.hermes/.env                 OPENROUTER_API_KEY, HERMES_LANGFUSE_*, OBSIDIAN_API_KEY, N8N_API_KEY
~/.hermes/config.yaml          modelo global + bloque kanban (autonomía) + mcpServers
~/.hermes/profiles/<rol>/config.yaml   modelo y autonomía POR PERFIL (overridea al global)
~/estudio-cognee/.env          LLM_* + EMBEDDING_* + DATA/SYSTEM_ROOT (lo usan los scripts de ingesta)
~/estudio-vault/agentes/<rol>/ notas de conocimiento por rol (origen de la ingesta)
~/estudio-vault/trayectorias/  notas de experiencia
```
Copia `.env.example` de este repo como plantilla. **Ningún `.env` va al repo.**

## Fase 0 — Hermes + seguridad primero

1. Instala Hermes Agent (`pip install hermes-agent` o el instalador oficial; sin Docker).
2. **Antes de poblar nada**, fija la config segura en `~/.hermes/config.yaml`:
   ```yaml
   kanban:
     dispatch_in_gateway: false
     auto_decompose: false
     max_in_progress_per_profile: 1
     failure_limit: 2
   ```
3. LLM a $0: en el bloque `model:` de `config.yaml`, `provider: openrouter` + `default: nex-agi/nex-n2-pro:free`. Key `OPENROUTER_API_KEY` en `~/.hermes/.env`.
   - **Verifica:** `hermes -z "ejecuta con terminal: echo OK"` → debe ejecutar la tool. Si el modelo no hace tool-calling, prueba otro free (gpt-oss-120b:free, qwen3-next-80b:free).

## Fase 1 — Perfiles + tablero

1. Crea un perfil por rol. Los 10 de este estudio (ajusta a tu equipo):
   ```bash
   for rol in estratega arquitecto disenador-uxui frontend backend devops-qa hunter sales soporte admin-finanzas; do
     hermes profile create "estudio-$rol"
   done
   ```
2. Cada perfil: un `SOUL.md` (usa `templates/molde-de-rol.md`) y una `description` discriminante (la usa el orquestador para asignar; ningún par de descriptions debe compartir keywords de ruteo).
3. **Verifica autonomía segura en global Y todos los perfiles** (el override por-perfil es la trampa #1 — ver lecciones):
   ```bash
   grep -E "dispatch_in_gateway|auto_decompose|max_in_progress" ~/.hermes/config.yaml
   for p in ~/.hermes/profiles/*/config.yaml; do echo "$p:"; grep -E "dispatch_in_gateway|auto_decompose|max_in_progress" "$p"; done
   # TODOS deben decir: dispatch_in_gateway: false, auto_decompose: false, max_in_progress_per_profile: 1
   ```

## Fase 2 — Visibilidad (workspace + Langfuse)

1. **hermes-workspace** (misión control visual): `git clone https://github.com/outsourc-e/hermes-workspace ~/hermes-workspace`, `pnpm install`. En su `.env`: `HERMES_API_URL=http://127.0.0.1:8642` (gateway) y `HERMES_DASHBOARD_URL=http://127.0.0.1:9119` (ajusta si tu dashboard usa otro puerto). Arranca con `pnpm dev` (o un LaunchAgent para persistencia). UI en `http://localhost:3210`.
2. **Langfuse**: cuenta free, keys `HERMES_LANGFUSE_PUBLIC_KEY` / `HERMES_LANGFUSE_SECRET_KEY` / `HERMES_LANGFUSE_BASE_URL` en `~/.hermes/.env`; `pip install langfuse`; `hermes plugins enable observability/langfuse`; reinicia el gateway.
   - **Verifica:** corre cualquier turno y confírmalo como traza en tu proyecto Langfuse.

## Fase 3 — Memoria (Cognee, $0)

1. venv aislado e instalación:
   ```bash
   python3 -m venv ~/.venvs/cognee
   ~/.venvs/cognee/bin/pip install cognee cognee-mcp fastembed
   ```
2. `~/estudio-cognee/.env` (los scripts lo exportan; sin esto el CLI escribe a OTRO grafo): ver `.env.example`. LLM apuntando a OpenRouter con prefijo `openai/` (`LLM_MODEL=openai/nex-agi/nex-n2-pro:free`), embeddings `fastembed` (locales, $0).
3. Registra el MCP en `~/.hermes/config.yaml` y reinicia el gateway:
   ```yaml
   mcp_servers:
     cognee:
       command: /Users/<tu-usuario>/.venvs/cognee/bin/cognee-mcp
       env: { LLM_PROVIDER: custom, LLM_MODEL: openai/nex-agi/nex-n2-pro:free, LLM_ENDPOINT: https://openrouter.ai/api/v1, LLM_API_KEY: ${OPENROUTER_API_KEY}, EMBEDDING_PROVIDER: fastembed, DATA_ROOT_DIRECTORY: /Users/<tu-usuario>/estudio-cognee/data, SYSTEM_ROOT_DIRECTORY: /Users/<tu-usuario>/estudio-cognee/system }
       connect_timeout: 120
   ```
4. Conocimiento por rol: crea `~/estudio-vault/agentes/<rol>/*.md` (formato en `templates/conocimiento/`) + `~/estudio-vault/agentes/_compartido/*.md`, y corre `scripts/ingest-role.sh <rol>`.
5. Experiencia (opcional, se llena trabajando): notas en `~/estudio-vault/trayectorias/`, luego `scripts/ingest-trajectories.sh`.
   - **Verifica (en el workspace, NO en `hermes -z` — el oneshot no carga MCPs lentos):** pregúntale a un agente algo de su conocimiento. Y directo: `~/.venvs/cognee/bin/cognee-cli search "<q>" -d estudio_trayectorias -t CHUNKS` (con el `.env` sourced) devuelve la nota correcta.

## Fase 4 — Bordes (Obsidian + n8n, opcional)

1. **Obsidian** + plugin community **"Local REST API"** (trae MCP). Settings → Community plugins → Browse → instalar → copia el API key del plugin a `OBSIDIAN_API_KEY`. Registra el MCP en `config.yaml` (`url: http://127.0.0.1:27123/mcp`, header Bearer), reinicia gateway. Deja Obsidian como login item (su MCP falla si la app está cerrada).
2. **n8n**: `npm i -g n8n`; LaunchAgent para persistencia; UI en `http://localhost:5678`. MCP del catálogo: `hermes mcp install n8n` (deshabilita las tools mutantes: activate/deactivate/container_logs). Webhooks con auth + rate-limit antes de activar.
   - **Verifica:** `curl -X POST http://localhost:5678/webhook/<tu-path> -H 'Content-Type: application/json' -d '{"nombre":"x"}'` crea una tarea en el kanban.

## Fase 5 — Goal Planner (procedimiento, no auto)

Descomposición segura de una meta (la meta debe estar en triage):
```bash
hermes kanban list                          # toma el task_id de la meta
python3 scripts/goal-plan.py <task_id>
```
Hace pre-flight (aborta si la autonomía no está apagada), descompone (motor nativo, UNA tarea), **bloquea los hijos despachables** y dibuja el árbol Mermaid en `~/estudio-vault/planes/`. Revisa en Obsidian, **promueve a mano** (`hermes kanban unblock <id>`). Rollback = `hermes kanban archive <hijos>`. **Nunca `decompose --all`.**
Códigos de salida: 2 uso/`--all`, 3 autonomía no segura, 4 sin hijos, 5 quedó un hijo despachable.

## Checklist final de seguridad (antes de cualquier push)

```bash
git grep -nE "OPENROUTER|LANGFUSE|OBSIDIAN_API_KEY|N8N_API_KEY|sk-or|sk-lf|eyJhbGci" -- ':!*.env.example' ':!.gitignore'
# Debe salir VACÍO. Cualquier match = un secreto a sacar antes de publicar.
```
- [ ] `hermes -z` con tool nativa funciona
- [ ] Autonomía segura en global Y los N perfiles
- [ ] Traza en Langfuse
- [ ] Recall de conocimiento y de trayectoria correcto (en workspace)
- [ ] Webhook con auth; tools mutantes de n8n off
- [ ] `git grep` de secretos vacío
