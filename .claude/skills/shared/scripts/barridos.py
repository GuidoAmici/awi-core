#!/usr/bin/env python3
"""Los barridos de limpieza, lanzados al abrir la sesión sin esperarlos.

Dos barridos existen para que la máquina no se llene y los dos dependían de que
alguien se acordara de correrlos, así que no corrían:

    supabase-sweep.py     baja los stacks de Supabase que nadie usa (~1,7 GiB c/u)
    worktree.py sweep     borra los worktrees de PRs mergeados o cerrados

`context_autosync.py start` llama a `lanzar()`, que los arranca **desacoplados**
(sesión propia, sin stdin ni stdout del hook) y vuelve enseguida: ninguno de los
dos puede demorar el primer mensaje. Corren como mucho una vez cada
`INTERVALO_S`: muchas sesiones por día no significan muchos barridos. Cada uno
anota su salida en `.claude/tmp/barridos.log`. Un fallo no frena nada.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import AWI_ROOT

TMP = AWI_ROOT / ".claude" / "tmp"
SELLO = TMP / "barridos.stamp"
LOG = TMP / "barridos.log"
INTERVALO_S = 3600

COMANDOS = {
    "supabase": [sys.executable, str(AWI_ROOT / ".claude" / "hooks" / "supabase-sweep.py")],
    "worktrees": [sys.executable, str(Path(__file__).resolve().parent / "worktree.py"), "sweep"],
}


def toca(sello: Path, ahora: float, intervalo: float = INTERVALO_S) -> bool:
    """Si pasó el intervalo desde la última corrida (o nunca corrió)."""
    try:
        return ahora - sello.stat().st_mtime >= intervalo
    except OSError:
        return True


def barrer() -> int:
    """Corre los dos barridos en serie y anota la salida. Nunca levanta."""
    TMP.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as log:
        for nombre, cmd in COMANDOS.items():
            log.write(f"\n== {time.strftime('%Y-%m-%d %H:%M:%S')} {nombre}\n")
            log.flush()
            try:
                subprocess.run(cmd, cwd=AWI_ROOT, stdin=subprocess.DEVNULL,
                               stdout=log, stderr=subprocess.STDOUT, timeout=1800)
            except Exception as e:
                log.write(f"falló: {e}\n")
    return 0


def lanzar(ahora: float | None = None) -> bool:
    """Arranca `barrer()` desacoplado y vuelve enseguida. Nunca levanta.

    Devuelve si lanzó. El sello se toca antes de lanzar: dos sesiones que abren
    juntas no barren dos veces.
    """
    try:
        if os.environ.get("AWI_NO_BARRIDOS"):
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
        sys.exit(barrer())
    print("lanzado" if lanzar() else "no tocaba (o AWI_NO_BARRIDOS)")
