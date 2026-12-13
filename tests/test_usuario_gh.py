"""El usuario de AWI es la cuenta activa de gh: lo alinea el SessionStart."""

import json

import pytest

import usuario_gh as ug


@pytest.fixture
def users(tmp_path, monkeypatch):
    monkeypatch.delenv("AWI_NO_ALINEAR_GH", raising=False)
    monkeypatch.setattr(ug, "USERS_DIR", tmp_path)
    monkeypatch.setattr(ug, "reinit_submodules", lambda gid: None)
    for gid, login in (("1001", "ana"), ("2002", "beto")):
        (tmp_path / gid).mkdir()
        (tmp_path / gid / "awi-user-profile.md").write_text(f"---\nlogin: {login}\n---\n")
    return tmp_path


def actual(users):
    return json.loads((users / "current-user.json").read_text())


def test_toma_la_cuenta_activa_de_gh(users, monkeypatch):
    ug.write_current_user("1001", "ana")
    monkeypatch.setattr(ug, "gh_current_user", lambda: {"id": 2002, "login": "beto"})
    assert "@beto" in ug.alinear()
    assert actual(users)["github-id"] == "2002"
    assert actual(users)["user"] == "_data/users/2002/"


def test_si_ya_coincide_no_toca_nada(users, monkeypatch):
    ug.write_current_user("1001", "ana")
    monkeypatch.setattr(ug, "gh_current_user", lambda: {"id": 1001, "login": "ana"})
    assert ug.alinear() == ""
    assert actual(users)["login"] == "ana"


def test_sin_gh_queda_como_estaba(users, monkeypatch):
    ug.write_current_user("1001", "ana")
    monkeypatch.setattr(ug, "gh_current_user", lambda: None)
    assert ug.alinear() == ""
    assert actual(users)["login"] == "ana"


def test_usuario_nuevo_se_prepara(users, monkeypatch):
    hechos = []
    monkeypatch.setattr(ug, "gh_current_user", lambda: {"id": 3003, "login": "caro"})
    monkeypatch.setattr(ug, "scaffold_user", lambda gid, login: hechos.append((gid, login)))
    ug.alinear()
    assert hechos == [("3003", "caro")]
    assert actual(users)["login"] == "caro"


def test_el_entorno_de_tests_no_alinea(users, monkeypatch):
    monkeypatch.setenv("AWI_NO_ALINEAR_GH", "1")
    monkeypatch.setattr(ug, "gh_current_user", lambda: {"id": 2002, "login": "beto"})
    assert ug.alinear() == ""
    assert not (users / "current-user.json").exists()


def test_gh_current_user_ignora_el_gh_token_del_entorno(monkeypatch):
    visto = {}

    class R:
        returncode = 0
        stdout = '{"id": 1001, "login": "ana"}'

    def falso(*a, **kw):
        visto.update(kw.get("env") or {})
        return R()

    monkeypatch.setenv("GH_TOKEN", "x")
    monkeypatch.setenv("GITHUB_TOKEN", "y")
    monkeypatch.setattr(ug.subprocess, "run", falso)
    assert ug.gh_current_user() == {"id": 1001, "login": "ana"}
    assert "GH_TOKEN" not in visto and "GITHUB_TOKEN" not in visto
