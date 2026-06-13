#!/usr/bin/env python3
"""Goal Planner SEGURO del estudio — la capa fina que el `decompose` nativo NO trae.

Usa el motor nativo `hermes kanban decompose` (no reinventa la descomposición) y le
añade lo único que le falta para ser seguro y revisable:

  1. PRE-FLIGHT: aborta si la autonomía no está apagada (dispatch_in_gateway / auto_decompose
     / max_in_progress_per_profile). Verifica, no asume — el incidente nació de un flag mutable.
  2. NUNCA --all: descompone UNA meta. `--all` barre toda la columna triage en cascada
     (el mecanismo exacto que explotó a 4165 tareas) y está PROHIBIDO por código.
  3. BLOQUEA los hijos tras descomponer: ningún tick los toma hasta que un humano los promueva
     (decompose deja algunos en 'ready'/'todo' = despachables; los pasamos a 'blocked').
  4. DIBUJA el árbol (Mermaid en una nota de Obsidian) para que el director lo revise visualmente.

Uso:  goal-plan.py <task_id>      (la meta debe estar en triage)
Rollback: archiva los hijos con `hermes kanban archive <ids>`.
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERMES = next((p for p in (
    os.path.expanduser("~/.local/bin/hermes"),
    os.path.expanduser("~/.hermes/hermes-agent/venv/bin/hermes"),
) if os.path.isfile(p)), shutil.which("hermes") or "hermes")
ENV = {**os.environ, "PATH": os.path.dirname(HERMES) + ":/usr/bin:/bin"}
PLANES = os.path.expanduser("~/estudio-vault/planes")
CONFIG = os.path.expanduser("~/.hermes/config.yaml")


def die(msg, code=1):
    print(f"✗ {msg}", file=sys.stderr)
    sys.exit(code)


def hermes(*args, timeout=180):
    return subprocess.run([HERMES, *args], env=ENV, capture_output=True, text=True, timeout=timeout)


def kanban_block():
    """Extrae el bloque `kanban:` de config.yaml (líneas a 2 espacios de indent)."""
    out, inblock = [], False
    for line in open(CONFIG):
        if line.startswith("kanban:"):
            inblock = True; continue
        if inblock:
            if line[:1] not in (" ", "\t", "\n"):
                break
            out.append(line)
    return "".join(out)


def preflight():
    kb = kanban_block()
    checks = {
        "dispatch_in_gateway: false": "dispatch_in_gateway no está en false",
        "auto_decompose: false": "auto_decompose no está en false",
        "max_in_progress_per_profile: 1": "max_in_progress_per_profile no está en 1",
    }
    bad = [msg for needle, msg in checks.items() if needle not in kb]
    if bad:
        for m in bad:
            print(f"  ✗ {m}", file=sys.stderr)
        die("ABORTO: el gateway no está en estado seguro. No descompongo.", 3)
    print("✓ pre-flight: autonomía apagada (dispatch/auto_decompose off, tope 1)")


def main():
    if len(sys.argv) != 2:
        die("uso: goal-plan.py <task_id>  (UNA meta en triage; jamás --all)", 2)
    task = sys.argv[1]
    if "--all" in task or not re.fullmatch(r"t_[a-f0-9]+", task):
        die("--all PROHIBIDO / id inválido. Solo UNA meta concreta (t_...).", 2)

    preflight()

    print(f"→ descomponiendo {task} con el motor nativo (una sola tarea)…")
    r = hermes("kanban", "decompose", task)
    out = (r.stdout + r.stderr).strip()
    print(out.splitlines()[-1] if out else "(sin salida)")
    ids = [i for i in re.findall(r"t_[a-f0-9]+", out) if i != task]
    if not ids:
        die("no se detectaron hijos en la salida de decompose", 4)

    def statuses():
        r = hermes("kanban", "list", "--json")
        try:
            return {t["id"]: t for t in json.loads(r.stdout)}
        except Exception:
            return {}

    # decompose crea un DAG: solo los hijos 'ready' (sin dependencias pendientes) son
    # despachables; el resto está gated por su predecesor (inerte hasta que aquel termine).
    # Bloqueamos los 'ready' → congela toda la cadena (el predecesor bloqueado nunca avanza).
    rows = statuses()
    ready_kids = [c for c in ids if rows.get(c, {}).get("status") == "ready"]
    for cid in ready_kids:
        hermes("kanban", "block", cid, "plan sin revisar (goal-plan.py)")

    # Invariante de seguridad: tras bloquear, NINGÚN hijo puede quedar en 'ready'.
    rows = statuses()
    still_ready = [c for c in ids if rows.get(c, {}).get("status") == "ready"]
    if still_ready:
        die(f"hijos aún despachables {still_ready} — NO seguro, revisa a mano", 5)
    gated = len(ids) - len(ready_kids)
    print(f"✓ plan congelado: {len(ready_kids)} raíz(es) bloqueada(s), {gated} gated por dependencia. Ningún hijo despachable.")
    goal = rows.get(task, {}).get("title", task)

    # Render Mermaid a una nota de Obsidian
    os.makedirs(PLANES, exist_ok=True)
    safe = re.sub(r"[^a-z0-9]+", "-", goal.lower())[:48].strip("-")
    note = os.path.join(PLANES, f"plan-{task}-{safe}.md")
    lines = ["```mermaid", "graph TD", f'  G["🎯 {goal}"]']
    for cid in ids:
        ct = rows.get(cid, {})
        title = ct.get("title", cid).replace('"', "'")
        st = ct.get("status", "?")
        lines.append(f'  G --> {cid}["{title}<br/>({st} · bloqueada)"]')
    lines.append("```")
    body = (
        f"# Plan: {goal}\n\n"
        f"Meta `{task}` descompuesta por el motor nativo. {len(ids)} subtareas, "
        f"todas **bloqueadas** para tu revisión. Promueve a mano las buenas "
        f"(`hermes kanban unblock <id>` / `promote`), archiva las malas "
        f"(`hermes kanban archive <id>` = rollback).\n\n" + "\n".join(lines) + "\n"
    )
    open(note, "w").write(body)
    print(f"✓ árbol dibujado: {note}")
    print("  revísalo en Obsidian (carpeta planes/) y promueve a mano lo aprobado.")


if __name__ == "__main__":
    main()
