#!/usr/bin/env python3
"""Guardas de una org: los comandos que no se corren contra su producción.

Las prohibiciones de prod («nada a prod sin hash», «nunca `--force`») eran una
oración que cada prompt de cron tenía que repetir y el modelo tenía que
acordarse de cumplir. Acá son un deny determinístico: `PreToolUse` de Bash las
lee y frena el comando antes de que corra.

El código vive en awi-core y **no sabe nada de ninguna org**. Cada org declara
lo suyo en su propio repo, `<org>/.awi/guardas.json`:

    {
      "gh_repos": ["Dueño/repo"],            # opcional: repos de GitHub de la org
      "reglas": [
        {"id": "sin-force",
         "patron": "git\\s+(?:-C\\s+\\S+\\s+)?push\\b.*(?:--force|\\s-f\\b)",
         "motivo": "Nunca --force.",
         "salvo_rama": ["scratch", "merge/*"]}, # opcional: ramas donde sí se permite (admite * y ?)
        {"id": "hash-con-el-operador",
         "patron": "gh\\s+variable\\s+set\\s+MIGRACIONES_APROBADAS\\b",
         "motivo": "Los hashes se aprueban con la cuenta del operador activa.",
         "salvo_gh_activo": ["Operador"]}      # opcional: cuentas de GitHub con las que sí se permite
      ]
    }

`salvo_gh_activo` exige que la cuenta **activa** de `gh` (la de `gh auth status`,
sin `GH_TOKEN` del entorno) sea una de las listadas, y que el comando no cambie de
cuenta: un `gh auth switch`/`login`, un `gh auth token --user` de otra cuenta o un
`GH_TOKEN=` armado a mano anulan la excepción. Permitir con la cuenta del operador
no es permitir switchear a ella.

Cuándo aplica una guarda a un comando:
- el directorio donde corre queda dentro de `_data/organizations/<org>/`
  (se sigue `cd <dir>`, `git -C <dir>` y `--workdir <dir>` dentro del mismo comando), o
- el comando nombra con `-R`/`--repo` uno de los `gh_repos` de la org.

El comando se parte en sus órdenes (por `;`, `&&`, `||`, `|` y saltos de línea
fuera de comillas) y el `patron` se compara con el **comienzo** de cada una,
sin los `VAR=valor` ni `sudo` del frente. Así un mensaje de commit que nombra
un comando prohibido no dispara la guarda.

Es un cinturón contra el olvido, no una frontera de seguridad: `bash -c "…"` lo
esquiva. Un `guardas.json` roto o ausente no frena nada.
"""

import json
import fnmatch
import os
import re
import shlex
import subprocess
from pathlib import Path

GUARDAS_RELPATH = Path(".awi") / "guardas.json"
SEPARADORES = {";", "&&", "||", "|", "&", "\n"}
GH_REPO_RE = re.compile(r"(?:^|\s)(?:-R|--repo)[=\s]+(\S+)")


def partir(comando: str) -> list[str]:
    """Las órdenes de un comando de shell, separadas fuera de comillas."""
    ordenes, actual, comilla, i = [], [], "", 0
    while i < len(comando):
        c = comando[i]
        if comilla:
            actual.append(c)
            if c == comilla:
                comilla = ""
            elif c == "\\" and comilla == '"' and i + 1 < len(comando):
                i += 1
                actual.append(comando[i])
        elif c in "'\"":
            comilla = c
            actual.append(c)
        else:
            doble = comando[i:i + 2]
            sep = doble if doble in SEPARADORES else (c if c in SEPARADORES else "")
            if sep:
                ordenes.append("".join(actual).strip())
                actual = []
                i += len(sep) - 1
            else:
                actual.append(c)
        i += 1
    ordenes.append("".join(actual).strip())
    return [o for o in ordenes if o]


def sin_prefijo(orden: str) -> str:
    """La orden sin los `VAR=valor` ni `sudo` del frente."""
    while True:
        nueva = re.sub(r"^(?:\w+=(?:\"[^\"]*\"|'[^']*'|\S*)\s+|sudo\s+)", "", orden)
        if nueva == orden:
            return orden
        orden = nueva


def directorio_de(orden: str, actual: Path) -> Path:
    """El directorio donde corre la orden: sigue `cd` y `git -C`."""
    try:
        tokens = shlex.split(orden)
    except ValueError:
        return actual
    destino = None
    if tokens[:1] == ["cd"] and len(tokens) > 1:
        destino = tokens[1]
    elif tokens[:2] == ["git", "-C"] and len(tokens) > 2:
        destino = tokens[2]
    if destino:
        p = Path(destino).expanduser()
        return p if p.is_absolute() else actual / p
    return actual


def workdir_de(orden: str, actual: Path) -> Path:
    """`--workdir <dir>` (supabase) redirige sólo a esa orden."""
    m = re.search(r"--workdir[=\s]+(\S+)", orden)
    if not m:
        return actual
    p = Path(m.group(1).strip("'\"")).expanduser()
    return p if p.is_absolute() else actual / p


def org_de(directorio: Path, orgs_dir: Path) -> str | None:
    """La org cuyo árbol contiene al directorio, o None."""
    try:
        rel = directorio.resolve().relative_to(orgs_dir.resolve())
    except (ValueError, OSError):
        return None
    return rel.parts[0] if rel.parts else None


def cargar(orgs_dir: Path, org: str) -> dict:
    try:
        datos = json.loads((orgs_dir / org / GUARDAS_RELPATH).read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def rama_de(directorio: Path) -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=directorio,
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip()
    except Exception:
        return ""


def gh_activo() -> str:
    """El login de la cuenta activa de gh, sin el GH_TOKEN/GITHUB_TOKEN del entorno; "" si no se sabe."""
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    try:
        r = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True,
                           text=True, timeout=10, env=env)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


CAMBIO_DE_CUENTA_RE = re.compile(r"\bgh\s+auth\s+(?:switch|login)\b")
TOKEN_DE_RE = re.compile(r"\bgh\s+auth\s+token\b[^;&|\n]*?--user[=\s]+['\"]?([\w-]+)")
TOKEN_A_MANO_RE = re.compile(r"\b(?:GH_TOKEN|GITHUB_TOKEN)=(?!['\"]?\$\(\s*gh\s+auth\s+token\b)")


def con_cuenta_permitida(comando: str, permitidas: list[str]) -> bool:
    """La cuenta activa está entre las permitidas y el comando no la cambia ni la suplanta."""
    permitidas_l = {p.lower() for p in permitidas}
    if CAMBIO_DE_CUENTA_RE.search(comando) or TOKEN_A_MANO_RE.search(comando):
        return False
    if any(m.group(1).lower() not in permitidas_l for m in TOKEN_DE_RE.finditer(comando)):
        return False
    return gh_activo().lower() in permitidas_l


def evaluar(comando: str, cwd: Path, orgs_dir: Path) -> str | None:
    """El motivo del bloqueo si alguna guarda de alguna org frena el comando; si no, None."""
    if not orgs_dir.is_dir():
        return None
    actual = cwd
    config: dict[str, dict] = {}

    def de(org: str) -> dict:
        if org not in config:
            config[org] = cargar(orgs_dir, org)
        return config[org]

    for orden in partir(comando):
        orden = sin_prefijo(orden)
        actual = directorio_de(orden, actual)
        orgs = set()
        propia = org_de(workdir_de(orden, actual), orgs_dir)
        if propia:
            orgs.add(propia)
        repos = {m.group(1).lower() for m in GH_REPO_RE.finditer(orden)}
        if repos:
            for org_dir in orgs_dir.iterdir():
                declarados = {r.lower() for r in de(org_dir.name).get("gh_repos", [])}
                if repos & declarados:
                    orgs.add(org_dir.name)
        for org in sorted(orgs):
            for regla in de(org).get("reglas", []):
                try:
                    if not re.match(regla["patron"], orden):
                        continue
                except (KeyError, TypeError, re.error):
                    continue
                salvo = regla.get("salvo_rama") or []
                if salvo and any(fnmatch.fnmatchcase(rama_de(actual), p) for p in salvo):
                    continue
                cuentas = regla.get("salvo_gh_activo") or []
                if cuentas and con_cuenta_permitida(comando, cuentas):
                    continue
                return (f"Guarda de {org} «{regla.get('id', '?')}»: "
                        f"{regla.get('motivo', 'comando prohibido contra prod')}")
    return None
