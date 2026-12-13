#!/usr/bin/env python3
"""Registro de invocaciones de skills.

Dos tipos de línea en el mismo archivo, y el corte importa:

**El uso, al empezar, desde código.** El hook `.claude/hooks/log-skill-use.py`
anota `outcome: "invoked"` en cuanto la skill entra, por cualquiera de sus dos
puertas:

- `UserPromptSubmit`: el operador tipea `/<skill>` → `origen: "operador"`,
  `fuente: "prompt"`. Ahí no hay llamada al tool Skill.
- `PreToolUse` con matcher `Skill`: el modelo invoca la skill →
  `origen: "modelo"`, `fuente: "tool"`.

Las dos llevan `sesion` (el `session_id` del hook). Como se anota al empezar,
una skill que se corta o una sesión que se compacta no pierden el registro.
Esta es la fuente confiable de **uso**.

**El resultado, al terminar, desde una skill.** El `log_command.py <skill>
<outcome>` que las `SKILL.md` llaman al final anota cómo terminó (`completed`,
`skipped`, `errored`, con `fuente: "skill"`). No cuenta como uso —el uso ya lo
anotó el hook—: es lo que el hook no puede saber. Si falta, el registro de uso
sigue completo.

El movimiento de instrucción a código es del PRD 4 (issue #83, subissue #102);
el registro al empezar, de la respuesta 303 del operador.

**Nunca levanta.** Es telemetría: un registro corrupto o un disco lleno no pueden
tumbar la skill que lo llama. `registrar()` devuelve si pudo escribir.

Uso (compatible con lo que las skills ya invocan):
    python3 log_command.py <command> <outcome>
    python3 log_command.py --conteo
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import CURRENT_USER, USERS_DIR
from sesion_perfil import perfil_de_sesion

CURRENT_USER_FILE = CURRENT_USER
VALID_OUTCOMES = {"completed", "skipped", "errored", "invoked"}

ARCHIVO = "command-log.jsonl"


def resolve_github_id() -> str:
    """El github-id del perfil de esta sesión, o el de current-user.json."""
    propio = perfil_de_sesion()
    if propio and propio.get("github-id"):
        return str(propio["github-id"])
    if not CURRENT_USER_FILE.exists():
        raise FileNotFoundError(
            f"current-user.json not found at {CURRENT_USER_FILE}. Run /awi:user entrar first."
        )
    data = json.loads(CURRENT_USER_FILE.read_text())
    github_id = data.get("github-id")
    if not github_id:
        raise ValueError("github-id not found in current-user.json")
    return str(github_id)


def registrar(command: str, outcome: str, fuente: str = "skill",
              origen: str | None = None, sesion: str | None = None) -> bool:
    """Anota una línea. Devuelve si pudo, y nunca levanta.

    `fuente` dice quién escribió la línea (`prompt`/`tool` = el hook, `skill` =
    el resultado que anota la skill); `origen` quién invocó (`operador` o
    `modelo`), y `sesion` el `session_id` de Claude Code. Los dos últimos sólo
    los conoce el hook, y van sólo si los hay.
    """
    try:
        log_dir = USERS_DIR / resolve_github_id()
        log_dir.mkdir(parents=True, exist_ok=True)
        entrada = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M"),
            "command": command,
            "outcome": outcome,
            "fuente": fuente,
        }
        if origen:
            entrada["origen"] = origen
        if sesion:
            entrada["sesion"] = sesion
        with (log_dir / ARCHIVO).open("a", encoding="utf-8") as f:
            f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
        return True
    except Exception:
        return False


def leer(archivo: Path) -> list[dict]:
    """Las entradas parseables del registro, salteando las que no lo son.

    Un registro con una línea corrupta —un write interrumpido— no puede volverse
    ilegible por completo: la telemetría existente es demasiado escasa para
    descartarla entera por una línea.
    """
    if not archivo.exists():
        return []
    entradas = []
    for linea in archivo.read_text(encoding="utf-8", errors="replace").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        try:
            dato = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if isinstance(dato, dict) and dato.get("command"):
            entradas.append(dato)
    return entradas


def es_uso(e: dict) -> bool:
    """Si la línea cuenta como un uso de la skill.

    Cuenta lo que anotó el hook (`invoked`) y las líneas viejas sin `fuente`, de
    antes del hook, que eran el único rastro de esos usos. No cuenta el
    resultado que una skill anota al terminar: ese uso ya lo contó el hook.
    """
    return e.get("outcome") == "invoked" or "fuente" not in e


def conteo(archivo: Path) -> dict[str, int]:
    """Cuántas veces se usó cada skill, de más a menos."""
    total: dict[str, int] = {}
    for e in leer(archivo):
        if not es_uso(e):
            continue
        total[e["command"]] = total.get(e["command"], 0) + 1
    return dict(sorted(total.items(), key=lambda kv: (-kv[1], kv[0])))


#: Nombre histórico, conservado porque las skills lo invocan por CLI y algún
#: script podría importarlo.
log_command = registrar


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--conteo":
        try:
            archivo = USERS_DIR / resolve_github_id() / ARCHIVO
        except Exception as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        datos = conteo(archivo)
        if not datos:
            print("Sin invocaciones registradas.")
            return 0
        for nombre, veces in datos.items():
            print(f"{veces:5}  {nombre}")
        return 0

    if len(sys.argv) != 3:
        print("Usage: log_command.py <command> <outcome> | --conteo", file=sys.stderr)
        print(f"Valid outcomes: {', '.join(sorted(VALID_OUTCOMES))}", file=sys.stderr)
        return 1

    command, outcome = sys.argv[1], sys.argv[2]
    if outcome not in VALID_OUTCOMES:
        print(
            f"Invalid outcome '{outcome}'. Valid: {', '.join(sorted(VALID_OUTCOMES))}",
            file=sys.stderr,
        )
        return 1

    # Desde una skill, al terminar: es el resultado, no el uso (ver docstring).
    registrar(command, outcome)
    return 0


if __name__ == "__main__":
    sys.exit(main())
