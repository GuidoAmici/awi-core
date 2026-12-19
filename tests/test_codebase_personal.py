"""Tests del codebase personal: código propio del operador, sin organización.

Se declara en el `user-submodules.json` con `"type": "codebase"` y vive dentro del
repo del usuario. Se resuelve como codebase: nunca entra al autosync de contexto.
Ids y nombres ficticios.
"""

import json
import subprocess
from pathlib import Path

import pytest

import manifest
import toggle_repo
from manifest import Repo, excluir_del_repo_del_usuario, plan

UID = "1234"
CB = {
    "type": "codebase", "active": True,
    "url": "https://github.com/ejemplo/app-demo.git",
    "path": f"_data/users/{UID}/codebase/app-demo", "branch": "main",
}
ORG = {
    "type": "org-workspace", "active": True,
    "url": "https://github.com/ejemplo/org-demo.git",
    "path": "_data/organizations/org-demo", "branch": "main",
}


def montar(tmp_path, monkeypatch, entradas):
    monkeypatch.setattr(
        manifest, "perfil_efectivo",
        lambda _r: {"github-id": UID, "login": "ejemplo"},
    )
    u = tmp_path / "_data" / "users" / UID
    u.mkdir(parents=True)
    (u / "user-submodules.json").write_text(json.dumps(entradas))
    return u


def test_se_resuelve_como_codebase_del_usuario(tmp_path, monkeypatch):
    montar(tmp_path, monkeypatch, {"app-demo": CB})
    repos, _ = plan(tmp_path)
    cb = next(r for r in repos if r.name == "app-demo")
    assert cb.is_codebase and cb.personal and cb.parent == UID
    assert cb.path == tmp_path / CB["path"]
    assert cb.url == CB["url"] and cb.branch == "main"


def test_no_entra_al_autosync_de_contexto(tmp_path, monkeypatch):
    import context_sync
    montar(tmp_path, monkeypatch, {"app-demo": CB})
    monkeypatch.setattr(context_sync, "AWI_ROOT", tmp_path)
    nombres = [r.name for r in context_sync.context_repos()]
    assert "app-demo" not in nombres and UID in nombres
    assert "app-demo" in [r.name for r in context_sync.context_repos(con_codebases=True)]


def test_inactivo_no_se_planea(tmp_path, monkeypatch):
    montar(tmp_path, monkeypatch, {"app-demo": {**CB, "active": False}})
    assert "app-demo" not in [r.name for r in plan(tmp_path)[0]]


def test_los_manifiestos_existentes_resuelven_igual(tmp_path, monkeypatch):
    montar(tmp_path, monkeypatch, {"org-demo": ORG})
    repos, _ = plan(tmp_path)
    assert [(r.name, r.parent, r.is_codebase, r.personal) for r in repos] == [
        ("org-demo", "AWI", False, False), (UID, "AWI", False, False),
    ]


def test_toggle_lo_lista_prende_y_apaga(tmp_path, monkeypatch):
    u = montar(tmp_path, monkeypatch, {"app-demo": CB})
    e = toggle_repo.togglear(tmp_path, "app-demo", False)
    assert e.tipo == "codebase" and not e.activo
    assert json.loads((u / "user-submodules.json").read_text())["app-demo"]["active"] is False


def _repo_usuario(tmp_path):
    u = tmp_path / "_data" / "users" / UID
    subprocess.run(["git", "init", "-q", str(u)], check=True)
    return u


def test_se_excluye_del_repo_del_usuario_una_sola_vez(tmp_path, monkeypatch):
    montar(tmp_path, monkeypatch, {"app-demo": CB})
    u = _repo_usuario(tmp_path)
    cb = next(r for r in plan(tmp_path)[0] if r.name == "app-demo")
    assert excluir_del_repo_del_usuario(tmp_path, cb)
    assert excluir_del_repo_del_usuario(tmp_path, cb)
    lineas = (u / ".git/info/exclude").read_text().splitlines()
    assert lineas.count("/codebase/app-demo/") == 1


def test_git_add_en_el_repo_del_usuario_no_traga_el_clon(tmp_path, monkeypatch):
    montar(tmp_path, monkeypatch, {"app-demo": CB})
    u = _repo_usuario(tmp_path)
    clon = u / "codebase" / "app-demo"
    clon.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(clon)], check=True)
    (clon / "a.txt").write_text("x")
    (u / "codebase" / "otro.md").write_text("versionado")
    excluir_del_repo_del_usuario(tmp_path, next(r for r in plan(tmp_path)[0] if r.personal))
    subprocess.run(["git", "-C", str(u), "add", "-A"], check=True)
    staged = subprocess.run(["git", "-C", str(u), "diff", "--cached", "--name-only"],
                            capture_output=True, text=True).stdout
    assert "codebase/otro.md" in staged and "app-demo" not in staged


def test_excluir_no_aplica_a_un_repo_que_no_es_personal(tmp_path):
    r = Repo("x", "u", "main", tmp_path / "x", "AWI")
    assert excluir_del_repo_del_usuario(tmp_path, r) is False


def test_worktree_lo_encuentra_por_nombre_y_por_id(tmp_path, monkeypatch):
    import worktree
    clon = tmp_path / "users" / UID / "codebase" / "app-demo"
    (clon / ".git").mkdir(parents=True)
    monkeypatch.setattr(worktree, "ORGANIZATIONS_DIR", tmp_path / "orgs")
    monkeypatch.setattr(worktree, "USERS_DIR", tmp_path / "users")
    found = worktree.all_codebases()
    assert found["app-demo"] == clon and found[f"{UID}/app-demo"] == clon
