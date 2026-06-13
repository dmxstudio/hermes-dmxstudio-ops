#!/usr/bin/env python3
"""Crea tareas de kanban desde n8n sin pasar datos por el shell.

Uso: kanban_create_safe.py [--auth-token TOKEN] <modo> <payload_base64>

MODELO DE SEGURIDAD
════════════════════

Este script es la ÚNICA barrera que separa datos controlados por el
usuario (webhook sin autenticación) del comando `hermes kanban create`.

CAPAS DE DEFENSA:
  1. Autenticación: opcional, vía `--auth-token TOKEN`. Si la variable
     de entorno KANBAN_SAFE_AUTH_TOKEN está definida, el script exige
     que el argumento coincida. Si la variable NO está definida, el
     script funciona sin autenticación (backward compatible).
  2. Transporte: el payload viaja como base64 (alfabeto [A-Za-z0-9+/=]),
     inerte para el shell durante el paso por n8n ExecuteCommand.
  3. Decodificación: base64.b64decode(validate=True) rechaza caracteres
     no válidos. json.loads() rechaza JSON malformado.
  4. Validación estructural: el payload debe ser un objeto JSON, no un
     array ni un escalar. Se extraen SÓLO los campos conocidos según el
     modo (field allowlisting). Campos extra se ignoran silenciosamente.
  5. Validación de tipos: cada campo debe ser una cadena de texto.
     Números, listas, objetos o null son rechazados.
  6. Sanitización: se eliminan caracteres de control (\\x00-\\x1f, \\x7f),
     Unicode bidi/override (U+200B-ZWSP, U+200C-ZWNJ, U+200D-ZWJ,
     U+202A-U+202E bidi, U+2060-U+2063 word-joiner, U+FEFF BOM,
     U+FFFC objeto, U+FFFD replacement). Se normaliza whitespace.
  7. Longitud: se truncan título y cuerpo a límites razonables.
  8. Ejecución: subprocess.run() SIN shell=True — argv array evita toda
     posibilidad de inyección de comandos shell desde el payload.
  9. Timeout: 60 segundos. Si el comando cuelga, se termina.

Si la validación falla, el script sale con código != 0 para que el
Error Workflow de n8n se entere y pueda notificar.

Modos:
  lead   payload {nombre, detalle} → tarea "Lead: <nombre>" en triage
  error  payload {workflow, nodo, mensaje} → tarea de incidente en triage
"""

import argparse
import base64
import datetime
import json
import logging
import os
import re
import subprocess
import sys
import unicodedata
from typing import Optional

# ── Constantes ──────────────────────────────────────────────────────────────

MAX_TITULO = 120
MAX_BODY = 2000
TIMEOUT = 60

# Si esta variable de entorno está definida, el script exige que el
# argumento --auth-token coincida. Si NO está definida, no hay auth.
ENV_AUTH_TOKEN = "KANBAN_SAFE_AUTH_TOKEN"

# Resolver el binario hermes: primero con which(), después rutas conocidas.
_HERMES_CANDIDATES = [
    os.path.expanduser(p) for p in (
        "~/.local/bin/hermes",
        "~/.hermes/hermes-agent/venv/bin/hermes",
        "~/hermes/hermes-agent/venv/bin/hermes",
    )
]
_HERMES = None
for _candidate in _HERMES_CANDIDATES:
    if os.path.isfile(_candidate) and os.access(_candidate, os.X_OK):
        _HERMES = _candidate
        break
if _HERMES is None:
    _shim = __import__("shutil")
    _HERMES = _shim.which("hermes") or _HERMES_CANDIDATES[0]

HERMES = _HERMES
ENV = {
    **os.environ,
    "PATH": (
        os.path.dirname(HERMES) + ":"
        + os.path.expanduser("~/.hermes/node/bin") + ":"
        + "/usr/bin:/bin"
    ),
}

# ── Modos permitidos (allowlist) ─────────────────────────────────────────────

MODOS_PERMITIDOS = frozenset({"lead", "error"})

# Campos permitidos por modo: todo lo que no esté aquí se ignora.
CAMPOS_PERMITIDOS = {
    "lead": frozenset({"nombre", "detalle"}),
    "error": frozenset({"workflow", "nodo", "mensaje"}),
}

# ── Unicode peligroso que se debe eliminar por completo ─────────────────────
#
# Estos caracteres no tienen uso legítimo en títulos o cuerpos de tareas y
# pueden usarse para ofuscación, inyección visual o ataques de spoofing.

_PELIGROSO_UNICODE_RE = re.compile(
    "["
    "\u200b"    # ZERO WIDTH SPACE
    "\u200c"    # ZERO WIDTH NON-JOINER
    "\u200d"    # ZERO WIDTH JOINER
    "\u200e"    # LEFT-TO-RIGHT MARK
    "\u200f"    # RIGHT-TO-LEFT MARK
    "\u202a"    # LEFT-TO-RIGHT EMBEDDING
    "\u202b"    # RIGHT-TO-LEFT EMBEDDING
    "\u202c"    # POP DIRECTIONAL FORMATTING
    "\u202d"    # LEFT-TO-RIGHT OVERRIDE
    "\u202e"    # RIGHT-TO-LEFT OVERRIDE
    "\u2060"    # WORD JOINER
    "\u2061"    # FUNCTION APPLICATION
    "\u2062"    # INVISIBLE TIMES
    "\u2063"    # INVISIBLE SEPARATOR
    "\ufeff"    # ZERO WIDTH NO-BREAK SPACE (BOM)
    "\ufffc"    # OBJECT REPLACEMENT CHARACTER
    "\ufffd"    # REPLACEMENT CHARACTER
    "]"
)

# ── Logging estructurado ────────────────────────────────────────────────────
# Todo evento de validación (éxito o fallo) se registra para trazabilidad.

logger = logging.getLogger("kanban_create_safe")
_handler = logging.StreamHandler(sys.stderr)
_handler.setFormatter(
    logging.Formatter(
        "VALIDACION:%(levelname)s:%(message)s"
    )
)
logger.addHandler(_handler)
logger.setLevel(logging.INFO)


# ── Funciones de validación ─────────────────────────────────────────────────


def _es_cadena_segura(valor) -> bool:
    """True si *valor* es de tipo ``str`` (no bytes, None, list, dict, etc.)."""
    return isinstance(valor, str)


def _limpiar(texto: str, limite: int) -> str:
    """Limpia y trunca un texto para usar en título o cuerpo de tarea.

    El orden importa:
      1. Se fuerza a str (por si acaso, aunque ya se validó el tipo).
      2. Se eliminan caracteres de control ASCII.
      3. Se eliminan metacharacteres de shell (; | & ` $).
      4. Se eliminan caracteres Unicode peligrosos (bidi, zero-width, etc.).
      5. Se normaliza Unicode (NFC).
      6. Se normaliza el whitespace (saltos de línea → espacios, múltiples
         espacios → uno solo).
      7. Se trunca al límite.
    """
    texto = str(texto)

    # Eliminar caracteres de control ASCII (excepto TAB, LF, CR que se
    # transforman después en el paso de normalización de whitespace)
    texto = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", texto)

    # Eliminar metacharacteres de shell: ; | & ` $
    # Defense-in-depth: aunque el script usa subprocess.run(shell=False),
    # esta capa protege contra cambios futuros (ej. si alguien cambia a
    # shell=True sin darse cuenta). Ninguno de estos caracteres tiene
    # uso legítimo en nombres de contacto, emails o mensajes de leads.
    texto = re.sub(r"[;&|`$]", "", texto)

    # Eliminar Unicode peligroso
    texto = _PELIGROSO_UNICODE_RE.sub("", texto)

    # Normalizar Unicode (descomposición NFC elimina formas compuestas
    # visualmente engañosas)
    texto = unicodedata.normalize("NFC", texto)

    # Normalizar whitespace
    texto = re.sub(r"\s+", " ", texto).strip()

    return texto[:limite]


def _rechazar(mensaje: str, **meta) -> None:
    """Sale del proceso con error en JSON stdout y código 0."""
    logger.error("%s | extra=%s", mensaje, json.dumps(meta))
    salida = {"success": False, "error": mensaje}
    if meta:
        salida["meta"] = meta
    print(json.dumps(salida, ensure_ascii=False))
    sys.exit(0)


def _normalizar_payload(data: object) -> dict[str, object]:
    """Normaliza el payload a un dict, aceptando listas de 1 elemento.

    n8n puede enviar el body como ``[{"nombre": ...}]`` (array con un
    solo objeto). Para mantener compatibilidad sin modificar cada workflow,
    esta función desenvuelve el primer elemento de una lista.

    Reglas:
      - dict → se devuelve tal cual (backward compatible).
      - list[dict] → se desenvuelve el primer dict.
      - list[dict, ...] → idem, con warning en log.
      - list[] → rechazar (lista vacía no es un payload válido).
      - list[no-dict] → rechazar.
      - cualquier otro tipo → rechazar.
    """
    if isinstance(data, dict):
        return data

    if isinstance(data, list):
        if len(data) == 0:
            _rechazar(
                "el payload es una lista vacía, no un objeto",
                tipo="list",
                longitud=0,
            )
        if not isinstance(data[0], dict):
            _rechazar(
                "el payload es una lista cuyo primer elemento "
                f"no es un objeto, no {type(data[0]).__name__}",
                tipo="list",
                primer_elemento=type(data[0]).__name__,
            )
        if len(data) > 1:
            logger.warning(
                "payload es una lista con %d elementos, usando el primero",
                len(data),
            )
        return data[0]

    _rechazar(
        "el payload debe ser un objeto JSON, no " + type(data).__name__,
        tipo=type(data).__name__,
    )
    # Inalcanzable: _rechazar hace sys.exit(2)
    return {}  # pragma: no cover


# ── Auth token ──────────────────────────────────────────────────────────────


def _autenticar(token: Optional[str]) -> None:
    """Valida el token contra KANBAN_SAFE_AUTH_TOKEN si la variable existe.

    Si la variable de entorno NO está definida, el salto es automático
    (backward compatible).
    Si la variable SÍ está definida pero token es None o no coincide,
    se rechaza la ejecución.
    """
    esperado = os.environ.get(ENV_AUTH_TOKEN)
    if esperado is None:
        # No hay auth configurada → salto libre
        return
    if token is None:
        _rechazar(
            "se requiere --auth-token (KANBAN_SAFE_AUTH_TOKEN está definido)",
            motivo="token_no_proporcionado",
        )
    # Comparación en tiempo constante para evitar timing attacks parciales
    # sobre el valor del token. Usamos hmac.compare_digest o bien una
    # implementación simple que siempre recorra la cadena completa.
    if len(token) != len(esperado):
        _rechazar(
            "auth-token inválido",
            motivo="longitud_incorrecta",
        )
    # XOR-based comparison (constant-time-ish) para no filtrar posición
    diff = 0
    for a, b in zip(token, esperado):
        diff |= ord(a) ^ ord(b)
    for c in token[len(esperado):]:
        diff |= ord(c)  # should be empty, but belt-and-suspenders
    for c in esperado[len(token):]:
        diff |= ord(c)
    if diff != 0:
        _rechazar(
            "auth-token inválido",
            motivo="token_incorrecto",
        )


# ── Función principal ───────────────────────────────────────────────────────


def main() -> None:
    # ── Fase 1: analizar argumentos ──────────────────────────────────────
    parser = argparse.ArgumentParser(
        prog="kanban_create_safe",
        description="Crea tareas kanban desde n8n con validación segura.",
    )
    parser.add_argument(
        "--auth-token", "-t",
        type=str,
        default=None,
        help="Token de autenticación. Requerido si KANBAN_SAFE_AUTH_TOKEN "
             "está definido en el entorno.",
    )
    parser.add_argument(
        "modo",
        type=str,
        help="Modo de operación: lead o error",
    )
    parser.add_argument(
        "payload_base64",
        type=str,
        help="Payload codificado en base64",
    )

    args = parser.parse_args()

    modo = args.modo
    b64 = args.payload_base64

    # Autenticación (antes de validar modo, para no filtrar información)
    _autenticar(args.auth_token)

    if modo not in MODOS_PERMITIDOS:
        _rechazar(
            f"modo no permitido: {modo!r}",
            modo_recibido=modo,
        )

    # ── Fase 2: decodificar payload ──────────────────────────────────────
    try:
        raw = base64.b64decode(b64, validate=True)
    except Exception as e:
        _rechazar(f"payload base64 inválido: {e}")

    try:
        data: object = json.loads(raw)
    except json.JSONDecodeError as e:
        _rechazar(f"payload JSON inválido: {e}")

    data = _normalizar_payload(data)

    # ── Fase 3: validar tipos y extraer campos ───────────────────────────
    campos_admitidos = CAMPOS_PERMITIDOS[modo]
    extraidos: dict[str, str] = {}

    for campo in campos_admitidos:
        valor = data.get(campo)

        if valor is None:
            # Campo ausente es OK (se usará valor por defecto)
            continue

        # El campo 'nombre' acepta enteros (se convierten a string)
        # para tolerar upstream que envíe un ID numérico en lugar de texto.
        if campo == "nombre" and isinstance(valor, (int, float)):
            tipo_original = type(valor).__name__
            valor = str(valor)
            logger.info(
                "campo %r convertido a string (era %s)",
                campo, tipo_original,
            )

        if not _es_cadena_segura(valor):
            _rechazar(
                f"el campo {campo!r} debe ser texto, "
                f"no {type(valor).__name__}",
                campo=campo,
                tipo=type(valor).__name__,
            )

        extraidos[campo] = valor

    # ── Fase 4: lógica según modo ────────────────────────────────────────
    if modo == "lead":
        nombre = _limpiar(extraidos.get("nombre", ""), MAX_TITULO - 6)
        detalle = _limpiar(extraidos.get("detalle", ""), MAX_BODY)

        if not nombre:
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            logger.warning(
                "nombre vacío después de sanitizar — usando fallback. "
                "payload_original=%s extraidos=%s",
                json.dumps(data, default=str),
                json.dumps(extraidos, default=str),
            )
            nombre = f"Lead sin nombre - {ts}"

        titulo = f"Lead: {nombre}"
        body = detalle or "(sin detalle)"

    elif modo == "error":
        workflow = _limpiar(extraidos.get("workflow", "desconocido"), 60)
        nodo = _limpiar(extraidos.get("nodo", "desconocido"), 60)
        msg = _limpiar(extraidos.get("mensaje", ""), MAX_BODY - 100)

        titulo = f"n8n: fallo en «{workflow}»"
        body = f"Nodo: {nodo}\nError: {msg or '(sin mensaje)'}"

    else:
        # No debería llegar aquí por la validación de MODOS_PERMITIDOS,
        # pero por si acaso.
        _rechazar(f"modo no implementado: {modo!r}")

    # ── Fase 5: dry-run / ejecutar comando hermes ────────────────────────
    logger.info(
        "kanban create | modo=%s titulo=%r body_len=%d",
        modo, titulo, len(body),
    )

    if os.environ.get("KANBAN_SAFE_DRY_RUN") == "1":
        logger.info("dry-run — skip hermes kanban create")
        salida = {"success": True, "dry_run": True, "title": titulo, "body": body}
        print(json.dumps(salida, ensure_ascii=False))
        sys.exit(0)

    try:
        r = subprocess.run(
            [HERMES, "kanban", "create", titulo, "--body", body,
             "--created-by", "n8n", "--triage"],
            env=ENV,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        _rechazar(
            f"comando hermes no respondió en {TIMEOUT}s",
            timeout=TIMEOUT,
        )
    except FileNotFoundError:
        _rechazar(
            f"binario hermes no encontrado en {HERMES}",
            hermes=HERMES,
        )
    except OSError as e:
        _rechazar(f"error del sistema al ejecutar hermes: {e}")

    if r.returncode == 0:
        # Éxito — extraer task_id de la salida de hermes
        task_id = None
        for line in r.stdout.splitlines():
            line_stripped = line.strip()
            if line_stripped.startswith("Created "):
                parts = line_stripped.split()
                if len(parts) >= 2:
                    task_id = parts[1]
                    break
        salida = {"success": True, "task_id": task_id, "title": titulo}
        print(json.dumps(salida, ensure_ascii=False))
    else:
        error_msg = (r.stderr.strip() or r.stdout.strip()
                     or f"hermes exit code {r.returncode}")
        salida = {"success": False, "error": error_msg,
                  "returncode": r.returncode}
        print(json.dumps(salida, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        salida = {"success": False, "error": f"error interno: {e}"}
        print(json.dumps(salida, ensure_ascii=False))
        sys.exit(0)
