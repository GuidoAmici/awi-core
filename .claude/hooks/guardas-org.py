#!/usr/bin/env python3
"""PreToolUse (Bash): frena los comandos que la org declaró prohibidos contra su prod.

La lógica y el formato de `<org>/.awi/guardas.json` están en
`.claude/skills/shared/scripts/guardas_org.py`. Este hook sólo lee el payload.

Protocolo: exit 2 = bloquear (stderr vuelve al agente). Cualquier otra falla
sale en silencio con 0: romper la sesión es peor que no vigilar.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "shared" / "scripts"))

try:
    from guardas_org import evaluar
    from paths import ORGANIZATIONS_DIR
except ImportError:
    sys.exit(0)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        comando = payload.get("tool_input", {}).get("command", "")
        motivo = evaluar(comando, Path(payload.get("cwd") or "."), ORGANIZATIONS_DIR) if comando else None
    except Exception:
        return 0
    if motivo:
        print(f"{motivo}\nSi el operador lo necesita, lo corre él.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
