#!/usr/bin/env python3
"""El ciclo de contexto compartido, disparado por hooks y no por instrucción.

`context_sync.py` es la mecánica; este módulo decide **cuándo** correrla sin
esperar a que una skill se acuerde. Lo llaman tres hooks de `.claude/settings.json`:

    start        SessionStart (startup, resume). Trae el contexto y publica lo que
                 quedó pendiente de otra sesión, antes del primer mensaje. Además
                 lanza en segundo plano la actualización de los plugins de
                 terceros (`plugin_autoupdate.py`) y los barridos de limpieza
                 (`barridos.py`: stacks de Supabase y worktrees terminados), que
                 no esperan.
    precompact   PreCompact (auto, manual). Publica y trae antes de compactar, y
                 le pide al resumen una sección con lo que `/awi:wrap-session`
                 registraría: el stdout de PreCompact son instrucciones para el
                 resumen.
    postcompact  SessionStart (compact). Le pide a la sesión que escriba esa
                 sección en las inferencias y los dailies, y que publique.

Por qué en dos tiempos: escribir una inferencia sobre el operador necesita al
modelo, y ningún hook puede hacer trabajar al modelo antes de compactar
(PreCompact sólo acepta comandos). Lo que sí puede es dirigir el resumen, que es
lo único que sobrevive. Así la información llega intacta al otro lado, y la
escribe la sesión que ya está corriendo, con el contexto cargado.

Un hook no debe frenar la sesión ni dejar un repo a medias:
- un candado de archivo evita que dos sesiones que arrancan juntas tiren de los
  mismos repos a la vez;
- git falla rápido sin red (sin prompt de credenciales, corte por velocidad
  baja) y hay un presupuesto de tiempo: los repos que no entran se saltean, en
  vez de que el hook muera por timeout a mitad de un rebase;
- el script siempre sale con 0. Un repo con conflicto, material sensible u otra
  rama se informa y no se resuelve solo, igual que en `/awi:wrap-session`.
"""

import fcntl
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import context_sync as cs
import sesion_perfil as sp
import usuario_gh
import barridos
import plugin_autoupdate
from paths import AWI_ROOT

LOCK_FILE = AWI_ROOT / ".claude" / "tmp" / "context-autosync.lock"
LOCK_WAIT_S = 20
#: Presupuesto total de git por corrida. El timeout del hook es más largo, así que
#: el corte siempre lo hace este script, entre repos, y nunca el hook.
BUDGET_S = 60
MAX_PARALELO = 6
NEEDS_HUMAN = ("conflicto", "sensible", "otra-rama", "error")

MENSAJES = {
    "start": "chore(sync): contexto pendiente de una sesión anterior",
    "precompact": "chore(sync): contexto de la sesión antes de compactar",
}

SECCION = "Para registrar (wrap)"

INSTRUCCIONES_RESUMEN = f"""\
Al final del resumen agregá una sección titulada «{SECCION}», escrita para que la
sesión pueda registrarla después de compactar sin volver a la conversación. Tres
partes, cada una con hechos concretos de esta conversación (fechas, números de
pregunta, PRs, archivos), nunca valoraciones:

1. Observaciones sobre el operador: cómo se comunicó, cómo decidió, qué pidió y
   qué necesitaba en realidad, qué corrigió de cómo se le responde. Una a tres,
   cada una con el hecho que la sostiene. Sólo lo que todavía no esté registrado
   en `agenda/user-profile-inference/`.
2. Completado desde el último registro: qué quedó terminado y dónde (repo, PR,
   commit), separado por organización.
3. Hilos abiertos: qué está hecho, qué falta y dónde quedó cada uno.

Si en la conversación ya se corrió /awi:wrap-session, la sección cubre sólo lo
posterior a ese cierre."""

INSTRUCCION_POST = f"""\
La conversación se acaba de compactar. Antes de seguir con la tarea, registrá la
sección «{SECCION}» del resumen como lo haría el Step 2 de /awi:wrap-session, sin
preguntar y sin imprimir progreso:

- las observaciones, en `<user-root>agenda/user-profile-inference/<fecha>-<login>.md`
  (formato `<details>` con Pros y Contras; no repitas las que ya estén);
- lo completado y los hilos abiertos, en el Session Log del daily del usuario y en
  el de cada organización tocada.

Después publicá con `python3 .claude/skills/shared/scripts/context_sync.py push
--repo <nombre> --message "<mensaje>"`, un push por repo con cambios y un mensaje
en Conventional Commits que diga qué se registró. Al terminar, retomá la tarea
donde estaba: este registro no se reporta como un cierre de sesión."""


class Candado:
    """Candado de archivo entre sesiones. Si no se consigue a tiempo, no se corre."""

    def __init__(self, path: Path, espera_s: float):
        self.path, self.espera_s, self.fd = path, espera_s, None

    def __enter__(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = open(self.path, "w")
        limite = time.monotonic() + self.espera_s
        while True:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except BlockingIOError:
                if time.monotonic() >= limite:
                    return False
                time.sleep(0.5)

    def __exit__(self, *exc) -> None:
        if self.fd:
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            self.fd.close()


def git_sin_esperas() -> None:
    """Que git falle rápido en vez de colgar el hook: sin prompts, sin red lenta."""
    os.environ.setdefault("GIT_TERMINAL_PROMPT", "0")
    os.environ.setdefault("GIT_HTTP_LOW_SPEED_LIMIT", "1000")
    os.environ.setdefault("GIT_HTTP_LOW_SPEED_TIME", "15")
    os.environ.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o ConnectTimeout=10")


def pendiente(r) -> bool:
    if not (r.path / ".git").exists() or cs.current_branch(r.path) != r.branch:
        return False
    return bool(cs.dirty_count(r.path) or cs.ahead_count(r.path, r.branch))


def sincronizar(r, mensaje: str, deadline: float, publicar: bool = True):
    """Publicar lo pendiente y traer un repo. Nunca lo deja a medias.

    Publica antes de traer: un `push` que choca con el remoto queda en
    «conflicto», y el `pull` siguiente lo rebasea; si eso deja commits locales,
    se vuelve a publicar. Así un repo termina al día o informado.
    """
    if time.monotonic() > deadline:
        return cs.Result(r.name, "salteado", "sin tiempo en este hook")
    if not publicar:
        # Un hook no puede preguntar con qué perfil publicar: trae y no publica.
        res = cs.pull_one(r)
        if res.state in NEEDS_HUMAN or not pendiente(r):
            return res
        return cs.Result(r.name, "sin-publicar",
                         "current-user.json no es el perfil de esta sesión; publicalo "
                         "con context_sync.py push, que pregunta antes")
    if pendiente(r):
        res = cs.push_one(r, mensaje)
        if res.state in ("sensible", "otra-rama", "error"):
            return res
    res = cs.pull_one(r)
    if res.state not in NEEDS_HUMAN and pendiente(r):
        empuje = cs.push_one(r, mensaje)
        if empuje.state != "al-día":
            res = empuje
    return res


def ciclo(modo: str, repos, budget_s: float = BUDGET_S,
          no_publicar: frozenset = frozenset()) -> list:
    """Sincroniza los repos en paralelo: son independientes, y la espera es de red.

    En serie, cinco repos sin novedades tardaban 14 s antes del primer mensaje.
    Un repo que no arrancó antes de agotar el presupuesto se saltea; uno que ya
    arrancó termina, porque cortarlo a mitad de un rebase es justo lo que no
    puede pasar.
    """
    mensaje = f"{MENSAJES[modo]} ({datetime.now():%d/%m %H:%M})"
    deadline = time.monotonic() + budget_s
    with ThreadPoolExecutor(max_workers=MAX_PARALELO) as pool:
        return list(pool.map(
            lambda r: sincronizar(r, mensaje, deadline, r.name not in no_publicar), repos))


def resumen(resultados: list) -> str:
    """Una línea para la sesión: qué se movió y qué necesita al operador."""
    movidos = [f"{'↓' if x.state == 'pulled' else '↑'} {x.repo}"
               for x in resultados if x.state in ("pulled", "publicado")]
    atencion = [x for x in resultados if x.state in NEEDS_HUMAN]
    salteados = [x.repo for x in resultados if x.state == "salteado"]
    partes = []
    if movidos:
        partes.append("Contexto compartido sincronizado: " + ", ".join(movidos) + ".")
    for x in atencion:
        partes.append(f"⚠ {x.repo}: {x.state} — {x.detail} (lo decide el operador; "
                      f"ver docs/agents/contexto-compartido.md).")
    for x in resultados:
        if x.state == "sin-publicar":
            partes.append(f"⚠ {x.repo}: sin publicar — {x.detail}.")
    if salteados:
        partes.append("Sin tiempo para: " + ", ".join(salteados)
                      + ". Corré context_sync.py pull.")
    return "\n".join(partes)


def correr(modo: str) -> str:
    """Corre el ciclo con candado. Devuelve el resumen, o "" si no hubo nada."""
    git_sin_esperas()
    with Candado(LOCK_FILE, LOCK_WAIT_S) as tengo:
        if not tengo:
            return "Contexto compartido: otra sesión lo está sincronizando; no se tocó."
        repos = cs.context_repos()
        otro = sp.desacople()
        no_publicar = frozenset({str(otro[0]["github-id"])}) if otro else frozenset()
        return resumen(ciclo(modo, repos, no_publicar=no_publicar)) if repos else ""


def sesion_del_hook() -> str | None:
    """El session_id del hook: del entorno, o del JSON que Claude Code manda por stdin."""
    sesion = sp.sesion_actual()
    if sesion or sys.stdin is None or sys.stdin.isatty():
        return sesion
    try:
        import json
        sesion = json.loads(sys.stdin.read() or "{}").get("session_id")
    except (ValueError, OSError, AttributeError):
        return None
    if sesion:
        os.environ[sp.SESION_ENV] = sesion   # para manifest y context_sync
    return sesion


def main(argv: list[str]) -> int:
    modo = argv[1] if len(argv) > 1 else ""
    try:
        sesion = sesion_del_hook()
        if modo == "start":
            # Antes que nada: el usuario de AWI es la cuenta activa de gh, y la sesión
            # nueva toma ese perfil. Una sesión que retoma conserva el suyo (ADR 0031).
            alineado = usuario_gh.alinear()
            if sesion:
                sp.asociar(sesion)
            plugin_autoupdate.lanzar()    # desacoplado: vuelve enseguida
            barridos.lanzar()             # ídem: Supabase huérfano y worktrees viejos
            texto = "\n".join(t for t in (alineado, sp.texto_de_contexto(), correr("start")) if t)
            if texto:
                print(texto)              # SessionStart: entra al contexto
        elif modo == "precompact":
            texto = correr("precompact")
            if texto:
                print(texto, file=sys.stderr)
            print(INSTRUCCIONES_RESUMEN)  # PreCompact: instrucciones para el resumen
        elif modo == "postcompact":
            if sesion:
                sp.asociar(sesion)        # sesión de antes de la asociación: la toma acá
            print(INSTRUCCION_POST)       # SessionStart (compact): entra al contexto
            perfil = sp.texto_de_contexto()
            if perfil:
                print(perfil)
        else:
            print(f"uso: {Path(argv[0]).name} start|precompact|postcompact", file=sys.stderr)
    except Exception as e:  # un hook nunca frena la sesión
        print(f"context_autosync ({modo}): {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
