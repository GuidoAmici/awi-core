#!/usr/bin/env python3
"""Registrar el uso de una skill al empezar — desde código, no por instrucción.

`log_command` se invocaba **por instrucción**, al final de cada `SKILL.md`: el
registro dependía de que el agente obedeciera y de que la skill llegara al
final. Si la skill se cortaba o la sesión se compactaba, el uso no quedaba.
Registrar una invocación es mecánica, y la mecánica va en código.

Una skill entra por dos puertas, y este hook está registrado en las dos
(`.claude/settings.json`):

- **`UserPromptSubmit`** — el operador tipea `/<skill> …`. No hay llamada al
  tool Skill: la skill se expande en el prompt. Se anota con
  `origen: "operador"`, `fuente: "prompt"`.
- **`PreToolUse` con matcher `Skill`** — el modelo invoca la skill. Se anota con
  `origen: "modelo"`, `fuente: "tool"`.

Las dos escriben `outcome: "invoked"` y el `session_id` en el mismo registro que
`log_command.py` (`_data/users/<github-id>/command-log.jsonl`). El
`log_command.py` que las skills llaman al final queda para el **resultado**
(`completed`/`errored`), no para el uso.

**Nunca bloquea ni falla ruidosamente.** Sin red, sin salida en stdout (en
`PreToolUse` una salida podría leerse como decisión de permiso), siempre sale
con 0: cualquier error se traga y la sesión sigue.

Ver PRD 4 (issue #83), subissue #102, y la respuesta 303 del operador.
"""

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1].parent
sys.path.insert(0, str(RAIZ / ".claude/skills/shared/scripts"))

#: `/awi:despertada newhaze`, `/awi:org nueva newhaze`, `/code-review ultra 42`. El nombre puede tener
#: guiones y dos puntos (las skills de plugin son `plugin:skill`). Tiene que
#: terminar en espacio o fin de texto: `/etc/hosts está roto` no es una skill.
INVOCACION = re.compile(r"^\s*/([a-zA-Z][a-zA-Z0-9:_-]*)(?=\s|$)")


def skill_invocada(prompt: str) -> str | None:
    m = INVOCACION.match(prompt or "")
    return m.group(1) if m else None


def uso(entrada: dict) -> tuple[str, str, str] | None:
    """(skill, fuente, origen) de un evento de hook, o None si no es un uso."""
    evento = entrada.get("hook_event_name")
    if evento == "PreToolUse" or "tool_name" in entrada:
        if entrada.get("tool_name") != "Skill":
            return None
        datos = entrada.get("tool_input")
        nombre = datos.get("skill") if isinstance(datos, dict) else None
        if not isinstance(nombre, str) or not nombre.strip():
            return None
        return nombre.strip().lstrip("/"), "tool", "modelo"
    nombre = skill_invocada(entrada.get("prompt") or "")
    return (nombre, "prompt", "operador") if nombre else None


def main() -> int:
    try:
        entrada = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    # Un JSON válido que no es un objeto —`[]`, `"algo"`, `null`— llegó a romper
    # esto, y el test lo encontró. Un hook que revienta ante una entrada rara es
    # un tapón en el camino del prompt.
    if not isinstance(entrada, dict):
        return 0

    try:
        hallado = uso(entrada)
        if not hallado:
            return 0
        nombre, fuente, origen = hallado
        sesion = entrada.get("session_id")

        from log_command import registrar

        registrar(nombre, "invoked", fuente=fuente, origen=origen,
                  sesion=sesion if isinstance(sesion, str) else None)
    except Exception:
        # Telemetría: nunca puede romper lo que instrumenta.
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
