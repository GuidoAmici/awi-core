"""Tests de la actualización de plugins de terceros al abrir la sesión.

Lo que importa: qué plugins entran, que no corra en cada sesión, y que lanzar
nunca frene ni rompa el arranque.
"""

import json
import os

import plugin_autoupdate as pa
from paths import AWI_ROOT


def test_elige_los_plugins_habilitados_de_marketplaces_ajenos():
    settings = {"enabledPlugins": {
        "mattpocock-skills@mattpocock": True,
        "answerable@awi": True,
        "superpowers@claude-plugins-official": True,
        "claude-hud@claude-hud": False,
        "linkify@claude-linkify": True,
        "raro": True,
    }}

    assert pa.plugins_de_terceros(settings) == [
        ("linkify", "claude-linkify"),
        ("mattpocock-skills", "mattpocock"),
    ]


def test_el_settings_real_incluye_mattpocock():
    settings = json.loads((AWI_ROOT / ".claude/settings.json").read_text())

    assert ("mattpocock-skills", "mattpocock") in pa.plugins_de_terceros(settings)


def test_corre_como_mucho_una_vez_por_intervalo(tmp_path):
    sello = tmp_path / "stamp"
    assert pa.toca(sello, 1000.0), "sin sello, toca"

    sello.touch()
    t = sello.stat().st_mtime
    assert not pa.toca(sello, t + 60)
    assert pa.toca(sello, t + pa.INTERVALO_S)


def test_lanzar_no_espera_y_no_relanza(tmp_path, monkeypatch):
    lanzados = []
    monkeypatch.delenv("AWI_NO_PLUGIN_UPDATE", raising=False)
    monkeypatch.setattr(pa, "TMP", tmp_path)
    monkeypatch.setattr(pa, "SELLO", tmp_path / "stamp")
    monkeypatch.setattr(pa.subprocess, "Popen", lambda *a, **k: lanzados.append((a, k)))

    assert pa.lanzar() is True
    assert pa.lanzar() is False, "la segunda sesión dentro del intervalo no relanza"
    assert len(lanzados) == 1
    _, kw = lanzados[0]
    assert kw["start_new_session"] is True, "desacoplado: el hook no lo espera"


def test_lanzar_nunca_levanta(tmp_path, monkeypatch):
    def explota(*a, **k):
        raise OSError("sin fork")

    monkeypatch.delenv("AWI_NO_PLUGIN_UPDATE", raising=False)
    monkeypatch.setattr(pa, "TMP", tmp_path)
    monkeypatch.setattr(pa, "SELLO", tmp_path / "stamp")
    monkeypatch.setattr(pa.subprocess, "Popen", explota)

    assert pa.lanzar() is False


def test_un_fallo_de_red_no_corta_los_demas(tmp_path, monkeypatch):
    """Un comando que falla o vence se anota y se sigue con el próximo."""
    llamados = []

    def run(cmd, **k):
        llamados.append(cmd)
        raise pa.subprocess.TimeoutExpired(cmd, 1)

    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps({"enabledPlugins": {"a@m1": True, "b@m2": True}}))
    monkeypatch.setattr(pa, "SETTINGS", settings)
    monkeypatch.setattr(pa, "TMP", tmp_path)
    monkeypatch.setattr(pa, "LOG", tmp_path / "log")
    monkeypatch.setattr(pa.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(pa.subprocess, "run", run)

    assert pa.actualizar() == 0
    assert len(llamados) == 4, "dos marketplaces y dos plugins, pese a los fallos"
    assert "TimeoutExpired" in (tmp_path / "log").read_text()


def test_sin_claude_en_el_path_no_hace_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(pa, "TMP", tmp_path)
    monkeypatch.setattr(pa, "LOG", tmp_path / "log")
    monkeypatch.setattr(pa.shutil, "which", lambda _: None)

    assert pa.actualizar() == 0


def test_conftest_apaga_la_actualizacion_real():
    assert os.environ.get("AWI_NO_PLUGIN_UPDATE")
