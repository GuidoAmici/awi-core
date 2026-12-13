#!/usr/bin/env python3
"""El perfil AWI de una sesión de Claude Code.

`current-user.json` dice qué perfil tiene activo la instancia **ahora**, y es uno
solo para todas las sesiones abiertas. Cuando una cambia de usuario
(`gh auth switch`, `/awi:user cambiar`), el archivo cambia para todas: una sesión
abierta empezaba a escribir y publicar en el repo de otro operador sin que nadie
se lo pidiera.

Por eso cada sesión queda **asociada** al perfil que estaba activo cuando
arrancó, y lo conserva aunque `current-user.json` cambie después. La asociación
vive en `_data/sesiones/<session_id>.json` (fuera de git: `_data/` lo está) y la
escribe el hook de SessionStart (`context_autosync.py start`). `current-user.json`
queda como el perfil con el que arranca la próxima sesión.

Quién la usa:
- `manifest.load_submodules` resuelve el repo del operador y sus orgs con el
  perfil de la sesión, así que `context_sync.py` e `init_orgs.py` publican y
  materializan lo de ese perfil;
- `log_command.py` y `current_user.py` anotan y resuelven con él;
- el hook `perfil-push.py` pregunta antes de un `context_sync.py push` cuando
  `current-user.json` ya no es el perfil de la sesión.

El id de la sesión llega en la variable `CLAUDE_CODE_SESSION_ID`, que Claude Code
pone en el entorno de cada comando y cada hook. Sin ella (un script corrido a
mano, un test) todo sigue como antes: manda `current-user.json`.

Uso:
    python3 sesion_perfil.py mostrar          # el perfil de esta sesión y el current-user, en JSON
    python3 sesion_perfil.py raiz             # el <user-root> de esta sesión
    python3 sesion_perfil.py asociar [--github-id ID]
                                              # asocia esta sesión al current-user, o a ID
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import AWI_ROOT, SESIONES_RELDIR, USERS_RELDIR

SESION_ENV = "CLAUDE_CODE_SESSION_ID"
#: Perfil pedido para un solo comando (`context_sync.py --perfil <github-id>`).
PERFIL_ENV = "AWI_PERFIL"
#: Una asociación sin tocar en este tiempo es de una sesión que ya no vuelve.
VIGENCIA_DIAS = 30


def sesion_actual() -> str | None:
    return os.environ.get(SESION_ENV) or None


def _archivo(sesion: str, awi_root: Path) -> Path:
    # El id viene de Claude Code, pero igual no dejamos que arme una ruta afuera.
    limpio = "".join(c for c in sesion if c.isalnum() or c in "-_")
    return awi_root / SESIONES_RELDIR / f"{limpio}.json"


def leer_current_user(awi_root: Path = AWI_ROOT) -> dict | None:
    f = awi_root / USERS_RELDIR / "current-user.json"
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return None


def _login_de(github_id: str, awi_root: Path) -> str | None:
    """El login de un perfil materializado, leído de su frontmatter."""
    perfil = awi_root / USERS_RELDIR / github_id / "awi-user-profile.md"
    try:
        for linea in perfil.read_text().splitlines()[1:]:
            if linea.strip() == "---":
                break
            if linea.startswith("login:"):
                return linea.split(":", 1)[1].strip() or None
    except OSError:
        pass
    cu = leer_current_user(awi_root)
    if cu and str(cu.get("github-id")) == github_id:
        return cu.get("login")
    return None


def _registro(github_id: str, login: str, sesion: str, user_repo: str | None = None) -> dict:
    return {
        "user": f"{USERS_RELDIR}/{github_id}/",
        "github-id": github_id,
        "login": login,
        "user_repo": user_repo or f"{login}/my-awi-user",
        "sesion": sesion,
        "asociada": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def perfil_de_sesion(sesion: str | None = None, awi_root: Path = AWI_ROOT) -> dict | None:
    sesion = sesion or sesion_actual()
    if not sesion:
        return None
    try:
        return json.loads(_archivo(sesion, awi_root).read_text())
    except (OSError, ValueError):
        return None


def asociar(sesion: str, awi_root: Path = AWI_ROOT, github_id: str | None = None) -> dict | None:
    """Asocia la sesión a un perfil y devuelve la asociación.

    Sin `github_id`, una sesión ya asociada **no cambia**: un resume o una
    compactación vuelven a pasar por acá y no tienen que llevarse el perfil que
    otra sesión activó mientras tanto. Una sesión nueva toma el current-user.

    Con `github_id` se reasocia a propósito (`/awi:user cambiar` en esta sesión).
    """
    if github_id is None:
        existente = perfil_de_sesion(sesion, awi_root)
        if existente:
            return existente
        cu = leer_current_user(awi_root)
        if not cu or not cu.get("github-id"):
            return None
        registro = _registro(str(cu["github-id"]), cu.get("login", ""), sesion,
                             cu.get("user_repo"))
    else:
        github_id = str(github_id)
        login = _login_de(github_id, awi_root)
        if not login:
            raise ValueError(f"no hay un perfil materializado con github-id {github_id} "
                             f"en {USERS_RELDIR}/")
        registro = _registro(github_id, login, sesion)

    f = _archivo(sesion, awi_root)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(registro, indent=2, ensure_ascii=False) + "\n")
    _podar(awi_root)
    return registro


def perfil_efectivo(awi_root: Path = AWI_ROOT, sesion: str | None = None) -> dict | None:
    """El perfil con el que trabaja esta sesión.

    En orden: el que se pidió para este comando (`PERFIL_ENV`, lo pone
    `context_sync.py --perfil`), el asociado a la sesión, el current-user.
    """
    pedido = os.environ.get(PERFIL_ENV)
    if pedido:
        login = _login_de(pedido, awi_root)
        if not login:
            raise ValueError(f"--perfil {pedido}: no hay un perfil materializado con ese "
                             f"github-id en {USERS_RELDIR}/")
        return _registro(pedido, login, sesion or sesion_actual() or "")
    return perfil_de_sesion(sesion, awi_root) or leer_current_user(awi_root)


def desacople(awi_root: Path = AWI_ROOT, sesion: str | None = None) -> tuple[dict, dict] | None:
    """(perfil de la sesión, current-user) si son perfiles distintos; si no, None."""
    propio = perfil_de_sesion(sesion, awi_root)
    cu = leer_current_user(awi_root)
    if propio and cu and str(propio.get("github-id")) != str(cu.get("github-id")):
        return propio, cu
    return None


def texto_de_contexto(awi_root: Path = AWI_ROOT, sesion: str | None = None) -> str:
    """Las líneas que el SessionStart le deja a la sesión sobre su perfil."""
    propio = perfil_de_sesion(sesion, awi_root)
    if not propio:
        return ""
    lineas = [f"Perfil AWI de esta sesión: @{propio['login']} (`{propio['user']}`). "
              f"Es tu <user-root> aunque `current-user.json` cambie; para leerlo: "
              f"`python3 .claude/skills/shared/scripts/sesion_perfil.py raiz`."]
    otro = desacople(awi_root, sesion)
    if otro:
        lineas.append(f"⚠ `current-user.json` hoy es @{otro[1].get('login')}: antes de "
                      f"publicar con `context_sync.py push` se te va a preguntar con qué "
                      f"perfil.")
    return "\n".join(lineas)


def _podar(awi_root: Path) -> None:
    limite = time.time() - VIGENCIA_DIAS * 86400
    for f in (awi_root / SESIONES_RELDIR).glob("*.json"):
        try:
            if f.stat().st_mtime < limite:
                f.unlink()
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="El perfil AWI de esta sesión de Claude Code")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("mostrar", help="el perfil de esta sesión y el current-user, en JSON")
    sub.add_parser("raiz", help="el <user-root> de esta sesión")
    a = sub.add_parser("asociar", help="asociar esta sesión al current-user, o a --github-id")
    a.add_argument("--github-id", help="reasociar a este perfil (ya materializado)")
    args = ap.parse_args(argv)

    if args.cmd == "mostrar":
        print(json.dumps({"sesion": sesion_actual(),
                          "perfil": perfil_efectivo(),
                          "asociado": perfil_de_sesion() is not None,
                          "current_user": leer_current_user()},
                         indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "raiz":
        perfil = perfil_efectivo()
        if not perfil:
            print("No hay perfil: corré /awi:user entrar.", file=sys.stderr)
            return 1
        print(perfil["user"])
        return 0
    # asociar
    sesion = sesion_actual()
    if not sesion:
        print(f"Falta {SESION_ENV}: esto se corre desde una sesión de Claude Code.",
              file=sys.stderr)
        return 1
    github_id = args.github_id
    if github_id is None:
        cu = leer_current_user()
        github_id = str(cu["github-id"]) if cu and cu.get("github-id") else None
    if github_id is None:
        print("No hay current-user.json: corré /awi:user entrar.", file=sys.stderr)
        return 1
    try:
        registro = asociar(sesion, github_id=github_id)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    print(f"Sesión asociada a @{registro['login']} ({registro['user']}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
