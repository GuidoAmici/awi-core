"""El perfil AWI de una sesión: se fija al arrancar y no lo cambia otra sesión.

Lo que importa: una sesión toma el current-user al asociarse y lo conserva
aunque current-user.json cambie; el manifiesto (y con él context_sync) publica
con ese perfil; el hook pregunta antes de publicar si los dos no coinciden, y el
ciclo automático, que no puede preguntar, trae pero no publica el repo de la
sesión.
"""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

import context_autosync as ca
import manifest
import sesion_perfil as sp

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "perfil-push.py"
ANA, BETO = ("1001", "ana"), ("2002", "beto")


def instancia(tmp_path: Path, actual=ANA) -> Path:
    users = tmp_path / "_data" / "users"
    for gid, login in (ANA, BETO):
        (users / gid).mkdir(parents=True)
        (users / gid / "awi-user-profile.md").write_text(
            f"---\ngithub-id: {gid}\nlogin: {login}\n---\n\n# {login}\n")
    cambiar_current(tmp_path, actual)
    return tmp_path


def cambiar_current(raiz: Path, perfil) -> None:
    gid, login = perfil
    (raiz / "_data" / "users" / "current-user.json").write_text(json.dumps(
        {"user": f"_data/users/{gid}/", "github-id": gid, "login": login}))


def cargar_hook():
    spec = importlib.util.spec_from_file_location("perfil_push", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── asociación ────────────────────────────────────────────────────────────────

def test_sesion_nueva_toma_el_current_user(tmp_path):
    raiz = instancia(tmp_path)
    reg = sp.asociar("s1", raiz)
    assert (reg["github-id"], reg["login"], reg["user"]) == ("1001", "ana",
                                                              "_data/users/1001/")


def test_el_cambio_de_current_user_no_mueve_la_sesion(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    cambiar_current(raiz, BETO)
    assert sp.asociar("s1", raiz)["login"] == "ana"      # resume o compactación
    assert sp.perfil_efectivo(raiz, "s1")["login"] == "ana"
    assert sp.asociar("s2", raiz)["login"] == "beto"  # una sesión nueva sí


def test_reasociar_a_proposito(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    assert sp.asociar("s1", raiz, github_id="2002")["login"] == "beto"
    with pytest.raises(ValueError):
        sp.asociar("s1", raiz, github_id="999")


def test_sin_sesion_manda_el_current_user(tmp_path):
    raiz = instancia(tmp_path, BETO)
    assert sp.perfil_efectivo(raiz, None)["login"] == "beto"


def test_el_perfil_pedido_gana(tmp_path, monkeypatch):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    monkeypatch.setenv(sp.PERFIL_ENV, "2002")
    assert sp.perfil_efectivo(raiz, "s1")["login"] == "beto"


def test_el_id_de_sesion_no_arma_rutas_afuera(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("../../x", raiz)
    assert list((raiz / "_data" / "sesiones").glob("*.json"))
    assert not (raiz.parent / "x.json").exists()


def test_manifiesto_resuelve_con_el_perfil_de_la_sesion(tmp_path, monkeypatch):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    cambiar_current(raiz, BETO)
    monkeypatch.setenv(sp.SESION_ENV, "s1")
    _, github_id, user_repo = manifest.load_submodules(raiz)
    assert (github_id, user_repo) == ("1001", "ana/my-awi-user")


def test_contexto_avisa_el_desacople(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    assert "@ana" in sp.texto_de_contexto(raiz, "s1")
    assert "⚠" not in sp.texto_de_contexto(raiz, "s1")
    cambiar_current(raiz, BETO)
    assert "@beto" in sp.texto_de_contexto(raiz, "s1")


# ── hook perfil-push ──────────────────────────────────────────────────────────

def pedido(comando: str, sesion="s1") -> dict:
    return {"tool_name": "Bash", "session_id": sesion, "tool_input": {"command": comando}}


PUSH = 'python3 .claude/skills/shared/scripts/context_sync.py push --repo newhaze --message "x"'


def test_hook_calla_si_coinciden(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    assert cargar_hook().decidir(pedido(PUSH), raiz) is None


def test_hook_pregunta_si_current_user_cambio(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    cambiar_current(raiz, BETO)
    out = cargar_hook().decidir(pedido(PUSH), raiz)["hookSpecificOutput"]
    assert out["permissionDecision"] == "ask"
    assert "@ana" in out["permissionDecisionReason"]
    assert "@beto" in out["permissionDecisionReason"]


def test_hook_nombra_el_perfil_pedido(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    cambiar_current(raiz, BETO)
    out = cargar_hook().decidir(pedido(PUSH + " --perfil 2002"), raiz)
    assert "2002" in out["hookSpecificOutput"]["permissionDecisionReason"]


def test_hook_ignora_lo_que_no_es_push(tmp_path):
    raiz = instancia(tmp_path)
    sp.asociar("s1", raiz)
    cambiar_current(raiz, BETO)
    hook = cargar_hook()
    assert hook.decidir(pedido("python3 .claude/skills/shared/scripts/context_sync.py status"), raiz) is None
    assert hook.decidir(pedido("git push origin main"), raiz) is None
    assert hook.decidir(pedido(PUSH, sesion="sin-asociar"), raiz) is None


# ── ciclo automático ──────────────────────────────────────────────────────────

def git(cwd: Path, *args: str) -> None:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_el_hook_trae_pero_no_publica_el_repo_de_la_sesion(tmp_path):
    remoto, local = tmp_path / "u.git", tmp_path / "u"
    git(tmp_path, "init", "--bare", "-q", "-b", "only", str(remoto))
    git(tmp_path, "clone", "-q", str(remoto), str(local))
    git(local, "config", "user.email", "t@t"); git(local, "config", "user.name", "t")
    (local / "a.md").write_text("a\n"); git(local, "add", "-A"); git(local, "commit", "-qm", "a")
    git(local, "push", "-q", "origin", "only")
    (local / "b.md").write_text("b\n")
    repo = manifest.Repo(name="1001", url=str(remoto), branch="only", path=local, parent="AWI")

    [res] = ca.ciclo("precompact", [repo], no_publicar=frozenset({"1001"}))

    assert res.state == "sin-publicar"
    assert (local / "b.md").exists()
    git(local, "fetch", "-q", "origin")
    r = subprocess.run(["git", "rev-list", "--count", "origin/only"], cwd=local,
                       capture_output=True, text=True)
    assert r.stdout.strip() == "1"
