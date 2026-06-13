#!/usr/bin/env bash
# Ingesta el conocimiento fundacional de un rol a un dataset Cognee aislado.
#
# Uso:  ./ingest-role.sh <rol> [--reset]
#   <rol>    nombre de carpeta bajo ~/estudio-vault/agentes/ (p.ej. disenador-uxui)
#   --reset  borra el dataset antes de re-ingestar (siembra limpia)
#
# CRÍTICO: cognee-cli NO lee ~/estudio-cognee/.env por su cuenta. Sin exportar
# el MISMO env que Hermes inyecta al MCP, escribiría a OTRO grafo (el default del
# venv) y el agente nunca vería estos datos. Por eso cargamos el .env aquí.
set -euo pipefail

ROL="${1:?uso: ingest-role.sh <rol> [--reset]}"
RESET="${2:-}"
VAULT="$HOME/estudio-vault/agentes"
CLI="$HOME/.venvs/cognee/bin/cognee-cli"
DATASET="estudio_$(echo "$ROL" | tr '-' '_')"

# Mismo env que el MCP cognee (ver ~/.hermes/config.yaml mcpServers.cognee)
set -a; source "$HOME/estudio-cognee/.env"; set +a

if [[ ! -d "$VAULT/$ROL" ]]; then
  echo "✗ no existe $VAULT/$ROL" >&2; exit 1
fi

if [[ "$RESET" == "--reset" ]]; then
  echo "→ reset dataset $DATASET"
  "$CLI" datasets delete "$DATASET" 2>/dev/null || true
fi

echo "→ ingesta de '$ROL' + _compartido al dataset '$DATASET'"
"$CLI" add --dataset-name "$DATASET" "$VAULT/$ROL"/*.md "$VAULT/_compartido"/*.md
echo "→ cognify (extracción de grafo — usa el LLM configurado; requiere key viva)"
"$CLI" cognify --datasets "$DATASET"
echo "✓ listo. Verifica con: $CLI datasets list"
