#!/usr/bin/env bash
# Ingesta el banco de trayectorias (ejecuciones exitosas) al dataset Cognee
# 'estudio_trayectorias'. Mismo patrón de env que ingest-role.sh.
#
# Uso:  ./ingest-trajectories.sh [--reset]
set -euo pipefail

RESET="${1:-}"
VAULT="$HOME/estudio-vault/trayectorias"
CLI="$HOME/.venvs/cognee/bin/cognee-cli"
DATASET="estudio_trayectorias"

# Mismo env que el MCP cognee (sin esto el CLI escribe a otro grafo)
set -a; source "$HOME/estudio-cognee/.env"; set +a

if [[ "$RESET" == "--reset" ]]; then
  # datasets delete exige el UUID, no el nombre → resolverlo primero
  DID="$("$CLI" datasets list 2>/dev/null | awk -v d="$DATASET" '$2==d {print $1}' | head -1)"
  if [[ -n "$DID" ]]; then echo "→ reset $DATASET ($DID)"; "$CLI" datasets delete -f "$DID" >/dev/null 2>&1 || true; fi
fi

if [[ -z "$(ls "$VAULT"/*.md 2>/dev/null | grep -v _README.md | head -1)" ]]; then echo "ℹ sin trayectorias aún (opcional) — nada que ingestar"; exit 0; fi
echo "→ ingesta de trayectorias al dataset '$DATASET'"
# excluye _README.md (no es una trayectoria)
files=$(ls "$VAULT"/*.md | grep -v '_README.md')
"$CLI" add --dataset-name "$DATASET" $files
echo "→ cognify (extracción de grafo — usa Nemotron free vía OpenRouter)"
"$CLI" cognify --datasets "$DATASET"
echo "✓ listo. Recupera con: mcp_cognee_search(query, datasets='$DATASET')"
