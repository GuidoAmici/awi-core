#!/usr/bin/env python3
"""Mantener al día los plugins de marketplaces de terceros, sin que nadie se acuerde.

AWI no guarda copias locales de skills ajenas (las de `mattpocock/skills` se
borraron en el PR que trajo este script): las usa desde el plugin. Una copia
local diverge del upstream en silencio; un plugin que no se actualiza también,
y el marketplace `mattpocock` llevaba tres meses sin refrescarse (1.2.3 contra
1.3.2 en el upstream) porque no tiene `autoUpdate` en `known_marketplaces.json`.

Qué actualiza: cada plugin habilitado en `.claude/settings.json` cuyo
marketplace no es `awi` (es esta instancia) ni `claude-plugins-official` (ese
lo actualiza Claude Code solo). Por plugin, dos pasos del CLI:

    claude plugin marketplace update <marketplace>
    claude plugin update <plugin>@<marketplace> --json

Cómo lo hace sin frenar la sesión: `context_autosync.py start` llama a
`lanzar()`, que arranca este script **desacoplado** (sesión propia, sin stdin ni
stdout del hook) y vuelve enseguida. El trabajo real —unos 30 s con red— pasa
en segundo plano. Además:
- corre como mucho una vez cada `INTERVALO_S`: muchas sesiones por día no
  significan muchos clones;
- cada comando tiene timeout, y un fallo (sin red, sin `claude` en el PATH, un
  marketplace que pide confirmar un comando) se anota en el log y se sigue;
- nunca pasa `-y`: un comando declarado por el marketplace lo confirma una
  persona, no un hook.

El resultado queda en `.claude/tmp/plugin-autoupdate.log`. Lo actualizado se
aplica al reiniciar la sesión, como cualquier `claude plugin update`.
"""

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import AWI_ROOT

SETTINGS = AWI_ROOT / ".claude" / "settings.json"
TMP = AWI_ROOT / ".claude" / "tmp"
SELLO = TMP / "plugin-autoupdate.stamp"
LOG = TMP / "plugin-autoupdate.log"

#: Marketplaces que no son de terceros o que Claude Code ya actualiza solo.
PROPIOS = {"awi", "claude-plugins-official"}
INTERVALO_S = 6 * 3600
TIMEOUT_S = 120


def plugins_de_terceros(settings: dict) -> list[tuple[str, str]]:
    """(plugin, marketplace) de cada plugin habilitado de un marketplace ajeno."""
    habilitados = settings.get("enabledPlugins") or {}
    pares = []
    for ident, activo in habilitados.items():
        if activo is not True or "@" not in ident:
            continue
        plugin, marketplace = ident.rsplit("@", 1)
        if marketplace not in PROPIOS:
            pares.append((plugin, marketplace))
    return sorted(pares)


def toca(sello: Path, ahora: float, intervalo: float = INTERVALO_S) -> bool:
    """Si pasó el intervalo desde la última corrida (o nunca corrió)."""
    try:
        return ahora - sello.stat().st_mtime >= intervalo
    except OSError:
        return True


def correr(cmd: list[str], log) -> bool:
    try:
        r = subprocess.run(cmd, cwd=AWI_ROOT, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=TIMEOUT_S)
        salida = (r.stdout.strip().splitlines() or [""])[-1]
        log.write(f"  {' '.join(cmd[1:])} → {r.returncode} {salida}\n")
        return r.returncode == 0
    except Exception as e:  # timeout, binario ausente: se anota y se sigue
        log.write(f"  {' '.join(cmd[1:])} → {type(e).__name__}: {e}\n")
        return False


def actualizar() -> int:
    """El trabajo en sí. Corre en segundo plano; siempre sale con 0."""
    claude = shutil.which("claude")
    TMP.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as log:
        log.write(f"{datetime.now():%Y-%m-%d %H:%M} plugin_autoupdate\n")
        if not claude:
            log.write("  sin `claude` en el PATH; nada que hacer\n")
            return 0
        try:
            settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
        except Exception as e:
            log.write(f"  settings.json ilegible: {e}\n")
            return 0
        pares = plugins_de_terceros(settings)
        for marketplace in sorted({m for _, m in pares}):
            correr([claude, "plugin", "marketplace", "update", marketplace], log)
        for plugin, marketplace in pares:
            correr([claude, "plugin", "update", f"{plugin}@{marketplace}", "--json"], log)
    return 0


def lanzar(ahora: float | None = None) -> bool:
    """Arranca `actualizar()` desacoplado y vuelve enseguida. Nunca levanta.

    Devuelve si lanzó. El sello se toca antes de lanzar: dos sesiones que abren
    juntas no clonan dos veces.
    """
    try:
        if os.environ.get("AWI_NO_PLUGIN_UPDATE"):
            return False
        if not toca(SELLO, time.time() if ahora is None else ahora):
            return False
        TMP.mkdir(parents=True, exist_ok=True)
        SELLO.touch()
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "run"],
            cwd=AWI_ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
        return True
    except Exception:
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        sys.exit(actualizar())
    print("lanzado" if lanzar() else "no tocaba (o AWI_NO_PLUGIN_UPDATE)")
