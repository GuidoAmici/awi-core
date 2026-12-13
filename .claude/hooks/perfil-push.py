#!/usr/bin/env python3
"""PreToolUse: pregunta antes de publicar si current-user.json ya no es el perfil de la sesión.

Cada sesión queda asociada al perfil AWI que estaba activo cuando arrancó
(`sesion_perfil.py`), y `context_sync.py push` publica con ése. Si mientras tanto
otra sesión cambió de usuario, `current-user.json` dice otro perfil, y publicar
sin decir nada sería elegir por el operador cuál de los dos va. Este hook no
bloquea: pide permiso (`ask`) y dice con qué perfil va a salir el push.

Sin asociación (una sesión de antes, un comando fuera de Claude Code) no hace
nada: rige `current-user.json`, como siempre.
"""

import json
import re
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1] / "skills" / "shared" / "scripts"
sys.path.insert(0, str(SHARED))
import sesion_perfil as sp

PUSH = re.compile(r"context_sync\.py[\"']?\s+(?:\S+\s+)*?push\b")
PERFIL = re.compile(r"--perfil[=\s]+[\"']?(\d+)")


def decidir(datos: dict, awi_root: Path = sp.AWI_ROOT) -> dict | None:
    """La respuesta del hook, o None si no hay nada que preguntar."""
    if datos.get("tool_name") != "Bash":
        return None
    comando = (datos.get("tool_input") or {}).get("command", "")
    if not PUSH.search(comando):
        return None
    sesion = datos.get("session_id") or sp.sesion_actual()
    otro = sp.desacople(awi_root, sesion)
    if not otro:
        return None
    propio, cu = otro

    pedido = PERFIL.search(comando)
    if pedido and pedido.group(1) != str(propio.get("github-id")):
        sale = f"el perfil {pedido.group(1)} que pide el comando (--perfil)"
    else:
        sale = f"@{propio.get('login')}, el de esta sesión"
    razon = (
        f"Esta sesión está asociada al perfil AWI @{propio.get('login')}, pero "
        f"current-user.json hoy es @{cu.get('login')} (lo cambió otra sesión o un "
        f"gh auth switch). Este push publica con {sale}: su repo de usuario y sus orgs. "
        f"¿Es ése el perfil con el que hay que publicar? Si no, rechazalo y decile a "
        f"Claude con cuál (context_sync.py push … --perfil <github-id>)."
    )
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": razon,
    }}


def main() -> None:
    try:
        datos = json.load(sys.stdin)
    except ValueError:
        return
    try:
        respuesta = decidir(datos)
    except Exception as e:  # un hook roto no frena la sesión
        print(f"perfil-push: {e}", file=sys.stderr)
        return
    if respuesta:
        print(json.dumps(respuesta, ensure_ascii=False))


if __name__ == "__main__":
    main()
