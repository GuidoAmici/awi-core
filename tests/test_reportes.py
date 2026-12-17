"""Reportes de cambios: períodos, git, decisiones, render, agregado y CLI."""
import subprocess
from datetime import date, datetime
from pathlib import Path

import reportes


def test_periodo_dia():
    p = reportes.periodo_de(date(2026, 12, 17), "dia")
    assert (p.clave, p.desde, p.hasta, p.ruta_rel) == ("2026-12-17", date(2026, 12, 17), date(2026, 12, 17), "diarios/2026/2026-12-17.md")


def test_sprint_es_semana_iso_lunes_a_domingo():
    p = reportes.periodo_de(date(2026, 12, 17), "sprint")
    assert (p.clave, p.desde, p.hasta, p.ruta_rel) == ("2026-W51", date(2026, 12, 14), date(2026, 12, 20), "sprints/2026-W51.md")


def test_sprint_que_cruza_el_anio():
    assert reportes.periodo_de(date(2027, 1, 1), "sprint").clave == "2026-W53"
    assert reportes.periodo_de(date(2026, 12, 28), "sprint").hasta == date(2027, 1, 3)


def test_trimestre_y_anio():
    t = reportes.periodo_de(date(2026, 12, 17), "trimestre")
    assert (t.clave, t.desde, t.hasta, t.ruta_rel) == ("2026-T4", date(2026, 10, 1), date(2026, 12, 31), "trimestres/2026-T4.md")
    assert reportes.periodo_de(date(2026, 5, 3), "trimestre").hasta == date(2026, 6, 30)
    a = reportes.periodo_de(date(2026, 12, 17), "anio")
    assert (a.clave, a.ruta_rel) == ("2026", "anios/2026.md")


def test_dias_de_un_sprint():
    assert len(reportes.dias_de(reportes.periodo_de(date(2026, 12, 17), "sprint"))) == 7


LOG = ("\x1eaaa111\x1f2026-12-17T02:30:00+00:00\x1fMerge pull request #1033 from o/fix/85\n"
       "A\tsupabase/migrations/20261217190000_avatars.sql\nM\tsrc/x.ts\n"
       "\x1ebbb222\x1f2026-12-17T15:00:00-03:00\x1ffeat(x): algo sin PR\n")


def test_parsear_log_saca_pr_url_y_migraciones():
    cs = reportes.parsear_log("r", "o", LOG)
    assert cs[0].pr == 1033 and cs[0].url == "https://github.com/o/r/pull/1033"
    assert cs[0].migraciones == ["20261217190000_avatars.sql"]
    assert cs[1].pr is None and cs[1].asunto == "feat(x): algo sin PR"


def test_pr_en_asunto_squash():
    cs = reportes.parsear_log("r", "o", "\x1eccc\x1f2026-12-17T10:00:00-03:00\x1ffix: algo (#42)\n")
    assert cs[0].pr == 42


def test_merge_a_las_2330_locales_cae_en_el_dia_local():
    cs = reportes.parsear_log("r", "o", LOG)
    assert cs[0].fecha.astimezone(reportes.TZ).date() == date(2026, 12, 16)


def test_cambios_en_rama_filtra_por_dia_local():
    fake = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, stdout=LOG, stderr="")
    cs = reportes.cambios_en_rama(Path("."), "r", "o", "prod", date(2026, 12, 17), date(2026, 12, 17), run=fake)
    assert [c.sha for c in cs] == ["bbb222"]


def test_rama_prod_prefiere_prod_luego_main():
    def fake(existentes):
        return lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0 if cmd[-1] in existentes else 1, "", "")
    assert reportes.rama_prod(Path("."), run=fake({"origin/prod", "origin/main"})) == "prod"
    assert reportes.rama_prod(Path("."), run=fake({"origin/main"})) == "main"
    assert reportes.rama_prod(Path("."), run=fake(set())) is None


ESTADO = "## Decisiones de Guido\n- **17/12 — 569:** diseño aprobado.\n- **16/12 — 551:** la segunda.\n## Otra\n- **17/12 — no:** fuera de sección\n"


def test_decisiones_del_dia():
    assert reportes.decisiones_en(ESTADO, date(2026, 12, 17), date(2026, 12, 17)) == ["**17/12 — 569:** diseño aprobado."]


def test_decisiones_de_un_rango():
    assert len(reportes.decisiones_en(ESTADO, date(2026, 12, 14), date(2026, 12, 20))) == 2


def test_decisiones_en_rango_que_cruza_el_anio():
    t = "## Decisiones de Guido\n- **30/12 — a:** x\n- **02/01 — b:** y\n"
    assert len(reportes.decisiones_en(t, date(2026, 12, 28), date(2027, 1, 3))) == 2


def test_render_tiene_las_siete_secciones_en_orden():
    p = reportes.periodo_de(date(2026, 12, 17), "dia")
    c = reportes.Cambio("r", "s", datetime(2026, 12, 17, 12, tzinfo=reportes.TZ), "feat: x", 5, "https://github.com/o/r/pull/5", [(7, "https://github.com/o/r/issues/7")], ["m.sql"])
    txt = reportes.render(p, reportes.Datos([c], [], [], [], []), "GuidoAmici", datetime(2026, 12, 18, 6, tzinfo=reportes.TZ))
    heads = [l for l in txt.splitlines() if l.startswith("## ")]
    assert heads == ["## Qué llegó a prod", "## Qué llegó a test", "## Migraciones aplicadas en prod", "## Cambios de flags", "## Incidentes", "## Decisiones del período", "## Plan del período siguiente"]
    assert "- [r#5](https://github.com/o/r/pull/5) feat: x" in txt and "  - Cierra [r#7](https://github.com/o/r/issues/7)" in txt
    assert "prs_prod: 1" in txt and "issues_cerrados: 1" in txt and "migraciones: 1" in txt


def test_escribir_conserva_el_plan(tmp_path):
    ruta = tmp_path / "d.md"
    ruta.write_text("---\nx: 1\n---\n## Qué llegó a prod\nviejo\n## Plan del período siguiente\nmi plan a mano\n")
    nuevo = "---\nx: 2\n---\n## Qué llegó a prod\nnuevo\n## Plan del período siguiente\nNada.\n"
    reportes.escribir(ruta, nuevo)
    t = ruta.read_text()
    assert "nuevo" in t and "mi plan a mano" in t and "Nada." not in t.split("## Plan del período siguiente")[1]


def _diario(raiz, d, n):
    p = reportes.periodo_de(date.fromisoformat(d), "dia")
    cs = [reportes.Cambio("r", f"s{i}", datetime.fromisoformat(d + "T12:00-03:00"), f"t{i}", 100 + n * 10 + i, f"https://github.com/o/r/pull/{100 + n * 10 + i}", [], []) for i in range(n)]
    f = raiz / p.ruta_rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(reportes.render(p, reportes.Datos(cs, [], [], [], []), "a", datetime(2026, 12, 18, tzinfo=reportes.TZ)))


def test_agregar_sprint_suma_y_tolera_huecos(tmp_path):
    _diario(tmp_path, "2026-12-14", 1)
    _diario(tmp_path, "2026-12-16", 2)  # el 15 no tiene archivo
    txt = reportes.agregar(tmp_path, reportes.periodo_de(date(2026, 12, 17), "sprint"))
    assert "prs_prod: 3" in txt and txt.count("](https://github.com/o/r/pull/") == 3


def test_agregar_sin_diarios_devuelve_none(tmp_path):
    assert reportes.agregar(tmp_path, reportes.periodo_de(date(2026, 12, 17), "anio")) is None


def test_repo_sin_clonar_se_saltea_con_aviso(tmp_path, capsys):
    (tmp_path / "codebases.json").write_text('{"falta": {"url": "https://github.com/o/falta.git", "branch": "dev"}}')
    d = reportes.datos_del_dia(tmp_path, date(2026, 12, 17), {}, run=lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debe correr git")))
    assert d.prod == [] and "falta" in capsys.readouterr().err


def test_repo_sin_prod_ni_main_se_saltea(tmp_path, capsys):
    (tmp_path / "codebases.json").write_text('{"r": {"url": "https://github.com/o/r.git"}}')
    (tmp_path / "codebase" / "r").mkdir(parents=True)
    run = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, "", "")
    d = reportes.datos_del_dia(tmp_path, date(2026, 12, 17), {}, run=run)
    assert d.prod == [] and "origin/main" in capsys.readouterr().err


def test_dia_sin_fuentes_no_escribe(tmp_path, monkeypatch):
    org = tmp_path / "org"
    org.mkdir()
    (org / "codebases.json").write_text("{}")
    (org / "agenda").mkdir()
    (org / "agenda/estado.md").write_text("")
    monkeypatch.setattr(reportes, "ORGANIZATIONS_DIR", tmp_path)
    monkeypatch.setattr(reportes, "_autor", lambda *a, **k: "x")
    assert reportes.main(["generar", "--org", "org", "--fecha", "2026-12-17"]) == 0
    assert not (org / "agenda/reportes/diarios/2026/2026-12-17.md").exists()


def test_dia_con_decision_escribe_y_retroactivo_agrega(tmp_path, monkeypatch, capsys):
    org = tmp_path / "org"
    (org / "agenda").mkdir(parents=True)
    (org / "codebases.json").write_text("{}")
    (org / "agenda/estado.md").write_text("## Decisiones de Guido\n- **15/12 — 1:** algo\n")
    monkeypatch.setattr(reportes, "ORGANIZATIONS_DIR", tmp_path)
    monkeypatch.setattr(reportes, "_autor", lambda *a, **k: "x")
    assert reportes.main(["retroactivo", "--org", "org", "--desde", "2026-12-14", "--hasta", "2026-12-20"]) == 0
    out = capsys.readouterr().out
    assert "escrito agenda/reportes/diarios/2026/2026-12-15.md" in out or "escrito diarios/2026/2026-12-15.md" in out
    assert (org / "agenda/reportes/sprints/2026-W51.md").exists()


def test_issues_cerrados_falla_devuelve_vacio():
    assert reportes.issues_cerrados("o", "r", 1, run=lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "x")) == []


def test_issues_cerrados_parsea():
    out = '{"closingIssuesReferences":[{"number":7,"url":"https://github.com/o/r/issues/7"}]}'
    assert reportes.issues_cerrados("o", "r", 1, run=lambda *a, **k: subprocess.CompletedProcess(a, 0, out, "")) == [(7, "https://github.com/o/r/issues/7")]
