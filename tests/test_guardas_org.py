"""Las guardas de org: el código es genérico, las reglas las trae el repo de cada org."""

import json
import subprocess
import sys

import pytest

import guardas_org as g

HOOK = g.Path(g.__file__).resolve().parents[3] / "hooks" / "guardas-org.py"

REGLAS = {
    "gh_repos": ["Acme/api"],
    "reglas": [
        {"id": "sin-variables", "patron": r"gh\s+variable\s+set\b", "motivo": "No tocar variables."},
        {"id": "sin-force", "patron": r"git\s+(?:-C\s+\S+\s+)?push\b.*(?:--force|\s-f\b)", "motivo": "Nunca --force."},
        {"id": "sin-merge-de-test",
         "patron": r"git\s+(?:-C\s+\S+\s+)?merge\b.*(?<![\w/-])(?:origin/)?test(?![\w/-])",
         "motivo": "Nunca test en una feature.", "salvo_rama": ["test"]},
    ],
}


@pytest.fixture
def orgs(tmp_path):
    org = tmp_path / "acme"
    (org / ".awi").mkdir(parents=True)
    (org / ".awi" / "guardas.json").write_text(json.dumps(REGLAS))
    (org / "codebase" / "api").mkdir(parents=True)
    (tmp_path / "otra" / "codebase").mkdir(parents=True)
    return tmp_path


def evaluar(orgs, comando, donde="acme/codebase/api"):
    return g.evaluar(comando, orgs / donde, orgs)


def test_frena_un_comando_prohibido_dentro_de_la_org(orgs):
    assert "sin-variables" in evaluar(orgs, "gh variable set X --body 1")
    assert "sin-force" in evaluar(orgs, "git push --force origin feat")
    assert "sin-force" in evaluar(orgs, "git push -f")


def test_deja_pasar_lo_permitido(orgs):
    assert evaluar(orgs, "git push -u origin feat") is None
    assert evaluar(orgs, "gh variable list") is None
    assert evaluar(orgs, "git merge origin/dev") is None
    assert evaluar(orgs, "git merge origin/test-fix") is None


def test_fuera_de_la_org_no_aplica(orgs):
    assert evaluar(orgs, "git push --force", donde="otra/codebase") is None
    assert g.evaluar("git push --force", orgs.parent, orgs) is None


def test_sigue_el_cd_y_git_C(orgs):
    fuera = orgs.parent
    assert g.evaluar(f"cd {orgs}/acme/codebase/api && git push --force", fuera, orgs)
    assert g.evaluar(f"git -C {orgs}/acme/codebase/api push --force", fuera, orgs)
    assert evaluar(orgs, f"cd {orgs}/otra && git push --force") is None


def test_workdir_de_supabase_ubica_la_org(orgs):
    regla = {"reglas": [{"id": "s", "patron": r"supabase\s+stop\b.*--no-backup", "motivo": "m"}]}
    (orgs / "acme" / ".awi" / "guardas.json").write_text(json.dumps(regla))
    assert g.evaluar(f"supabase stop --no-backup --workdir {orgs}/acme/codebase/api", orgs.parent, orgs)
    assert g.evaluar("supabase stop --no-backup --workdir /tmp/x", orgs.parent, orgs) is None


def test_el_repo_de_gh_ubica_la_org_sin_importar_el_cwd(orgs):
    assert g.evaluar("gh variable set X -R Acme/api", orgs.parent, orgs)
    assert g.evaluar("gh variable set X --repo=acme/API", orgs.parent, orgs)
    assert g.evaluar("gh variable set X -R Otro/repo", orgs.parent, orgs) is None


def test_un_mensaje_que_nombra_el_comando_no_dispara(orgs):
    assert evaluar(orgs, 'git commit -m "no usar git push --force ni gh variable set"') is None
    assert evaluar(orgs, "echo 'gh variable set'") is None


def test_encadenado_y_prefijos(orgs):
    assert evaluar(orgs, "ls && git push --force")
    assert evaluar(orgs, "FOO=1 git push --force")
    assert evaluar(orgs, "true; gh variable set A")


def test_salvo_rama(orgs, monkeypatch):
    monkeypatch.setattr(g, "rama_de", lambda d: "test")
    assert evaluar(orgs, "git merge origin/test") is None
    monkeypatch.setattr(g, "rama_de", lambda d: "feat/x")
    assert "sin-merge-de-test" in evaluar(orgs, "git merge origin/test")


def test_config_rota_o_ausente_no_frena(orgs):
    (orgs / "acme" / ".awi" / "guardas.json").write_text("{no es json")
    assert evaluar(orgs, "git push --force") is None
    assert g.evaluar("git push --force", orgs / "x", orgs / "no-existe") is None


def test_patron_invalido_se_ignora(orgs):
    (orgs / "acme" / ".awi" / "guardas.json").write_text(json.dumps({"reglas": [{"patron": "("}, {"id": "x"}]}))
    assert evaluar(orgs, "git push --force") is None


def correr_hook(payload):
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                          capture_output=True, text=True)


def test_el_hook_sale_0_ante_basura_y_ante_un_comando_inocuo():
    assert subprocess.run([sys.executable, str(HOOK)], input="no json", capture_output=True, text=True).returncode == 0
    assert correr_hook({"tool_input": {"command": "ls"}, "cwd": "/tmp"}).returncode == 0


def test_salvo_rama_admite_comodines(orgs, monkeypatch):
    reglas = json.loads(json.dumps(REGLAS))
    reglas["reglas"][2]["salvo_rama"].append("merge/*-en-test")
    (orgs / "acme" / ".awi" / "guardas.json").write_text(json.dumps(reglas))
    monkeypatch.setattr(g, "rama_de", lambda d: "merge/38-pedido-en-test")
    assert evaluar(orgs, 'git merge --no-ff feat/38-pedido -m "llevar a test"') is None
    monkeypatch.setattr(g, "rama_de", lambda d: "feat/38-pedido")
    assert "sin-merge-de-test" in evaluar(orgs, "git merge origin/test")


def con_regla_de_hash(orgs):
    reglas = json.loads(json.dumps(REGLAS))
    reglas["reglas"].insert(0, {"id": "hash-con-el-operador",
                                "patron": r"gh\s+variable\s+set\s+MIGRACIONES_APROBADAS\b",
                                "motivo": "Con la cuenta del operador activa.",
                                "salvo_gh_activo": ["ana"]})
    reglas["reglas"][1]["patron"] = r"gh\s+variable\s+set\b(?!\s+MIGRACIONES_APROBADAS\b)"
    (orgs / "acme" / ".awi" / "guardas.json").write_text(json.dumps(reglas))


HASH = 'gh variable set MIGRACIONES_APROBADAS -R Acme/api --body "$ACTUAL,1:abc"'


def test_salvo_gh_activo_deja_aprobar_con_la_cuenta_activa(orgs, monkeypatch):
    con_regla_de_hash(orgs)
    monkeypatch.setattr(g, "gh_activo", lambda: "ana")
    assert evaluar(orgs, HASH) is None
    assert evaluar(orgs, f'export GH_TOKEN="$(gh auth token --user ana)" && {HASH}') is None
    # La excepción es sólo para el hash: otra variable sigue frenada.
    assert "sin-variables" in evaluar(orgs, "gh variable set OTRA --body 1")


def test_salvo_gh_activo_frena_con_otra_cuenta_activa(orgs, monkeypatch):
    con_regla_de_hash(orgs)
    monkeypatch.setattr(g, "gh_activo", lambda: "beto")
    assert "hash-con-el-operador" in evaluar(orgs, HASH)
    monkeypatch.setattr(g, "gh_activo", lambda: "")
    assert "hash-con-el-operador" in evaluar(orgs, HASH)


def test_salvo_gh_activo_no_permite_switchear_ni_suplantar(orgs, monkeypatch):
    con_regla_de_hash(orgs)
    monkeypatch.setattr(g, "gh_activo", lambda: "ana")
    assert "hash-con-el-operador" in evaluar(orgs, f"gh auth switch --user ana && {HASH}")
    assert "hash-con-el-operador" in evaluar(orgs, f'GH_TOKEN="$(gh auth token --user beto)" {HASH}')
    assert "hash-con-el-operador" in evaluar(orgs, f"GH_TOKEN=ghp_xxx {HASH}")
    assert "hash-con-el-operador" in evaluar(orgs, f"export GITHUB_TOKEN=abc && {HASH}")
