"""Tests del ciclo de contexto disparado por hooks.

Lo que importa: el hook publica lo pendiente y trae lo ajeno sin dejar un repo a
medias, respeta el presupuesto de tiempo y siempre sale con 0, y cada modo
imprime lo que su evento espera (contexto para la sesión, o instrucciones para
el resumen).
"""

import subprocess
from pathlib import Path

import context_autosync as ca
import context_sync as cs
from manifest import Repo


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, f"git {' '.join(args)} falló: {r.stderr}"
    return r


def make_repo(tmp_path: Path, name: str) -> tuple[Repo, Path, Path]:
    remote = tmp_path / f"{name}.git"
    git(tmp_path, "init", "--bare", "-q", "-b", "only", str(remote))
    seed = tmp_path / f"{name}-seed"
    git(tmp_path, "clone", "-q", str(remote), str(seed))
    git(seed, "config", "user.email", "seed@t"); git(seed, "config", "user.name", "Seed")
    (seed / "nota.md").write_text("original\n")
    git(seed, "add", "-A"); git(seed, "commit", "-qm", "inicial")
    git(seed, "push", "-q", "origin", "only")
    local, other = tmp_path / f"{name}-local", tmp_path / f"{name}-other"
    for p, who in ((local, "local"), (other, "compa")):
        git(tmp_path, "clone", "-q", "--branch", "only", str(remote), str(p))
        git(p, "config", "user.email", f"{who}@t"); git(p, "config", "user.name", who)
    return Repo(name=name, url=str(remote), branch="only", path=local, parent="AWI"), local, other


def head_remoto(local: Path) -> str:
    git(local, "fetch", "-q", "origin")
    return git(local, "rev-parse", "origin/only").stdout.strip()


def test_publica_lo_local_y_trae_lo_ajeno(tmp_path):
    repo, local, other = make_repo(tmp_path, "org")
    (other / "ajeno.md").write_text("del compañero\n")
    git(other, "add", "-A"); git(other, "commit", "-qm", "aporte"); git(other, "push", "-q", "origin", "only")
    (local / "daily.md").write_text("session log\n")

    [res] = ca.ciclo("precompact", [repo])

    assert res.state in ("pulled", "publicado")
    assert (local / "ajeno.md").exists()
    assert head_remoto(local) == git(local, "rev-parse", "HEAD").stdout.strip()
    assert cs.dirty_count(local) == 0
    msg = git(local, "log", "-1", "--format=%s", "--", "daily.md").stdout
    assert msg.startswith("chore(sync): contexto de la sesión antes de compactar")


def test_sin_cambios_no_commitea(tmp_path):
    repo, local, _ = make_repo(tmp_path, "org")
    antes = git(local, "rev-parse", "HEAD").stdout

    [res] = ca.ciclo("start", [repo])

    assert res.state == "al-día"
    assert git(local, "rev-parse", "HEAD").stdout == antes


def test_conflicto_se_informa_y_no_queda_a_medias(tmp_path):
    repo, local, other = make_repo(tmp_path, "org")
    (other / "nota.md").write_text("versión del compañero\n")
    git(other, "commit", "-qam", "compa"); git(other, "push", "-q", "origin", "only")
    (local / "nota.md").write_text("versión local\n")

    [res] = ca.ciclo("start", [repo])

    assert res.state == "conflicto"
    assert not (local / ".git" / "rebase-merge").exists()
    assert not (local / ".git" / "rebase-apply").exists()


def test_otra_rama_no_se_toca(tmp_path):
    repo, local, _ = make_repo(tmp_path, "org")
    git(local, "checkout", "-qb", "feature")
    (local / "x.md").write_text("x\n")

    [res] = ca.ciclo("start", [repo])

    assert res.state == "otra-rama"
    assert cs.dirty_count(local) == 1


def test_presupuesto_agotado_saltea_sin_tocar(tmp_path):
    repo, local, _ = make_repo(tmp_path, "org")
    (local / "x.md").write_text("x\n")

    [res] = ca.ciclo("start", [repo], budget_s=-1)

    assert res.state == "salteado"
    assert cs.dirty_count(local) == 1
    assert "Sin tiempo para: org" in ca.resumen([res])


def test_resumen_vacio_si_no_se_movio_nada():
    assert ca.resumen([cs.Result("org", "al-día")]) == ""


def test_resumen_nombra_lo_que_necesita_al_operador():
    texto = ca.resumen([cs.Result("org", "pulled"), cs.Result("yo", "sensible", "hay material sensible")])
    assert "↓ org" in texto
    assert "⚠ yo: sensible" in texto


def test_candado_ocupado_no_corre(tmp_path):
    lock = tmp_path / "l.lock"
    with ca.Candado(lock, 0) as primero:
        with ca.Candado(lock, 0) as segundo:
            assert primero and not segundo


def test_precompact_imprime_instrucciones_para_el_resumen(monkeypatch, capsys):
    monkeypatch.setattr(ca, "correr", lambda modo: "Contexto compartido sincronizado: ↑ org.")
    assert ca.main(["x", "precompact"]) == 0
    out, err = capsys.readouterr()
    assert ca.SECCION in out and "Observaciones sobre el operador" in out
    assert "↑ org" in err and "↑ org" not in out   # el resultado de git no ensucia el resumen


def test_postcompact_pide_registrar_y_publicar(capsys):
    assert ca.main(["x", "postcompact"]) == 0
    out = capsys.readouterr().out
    assert ca.SECCION in out and "user-profile-inference" in out and "context_sync.py push" in out


def test_un_error_nunca_frena_la_sesion(monkeypatch, capsys):
    def explota(modo):
        raise RuntimeError("sin red")
    monkeypatch.setattr(ca, "correr", explota)
    assert ca.main(["x", "start"]) == 0
    assert "sin red" in capsys.readouterr().err
