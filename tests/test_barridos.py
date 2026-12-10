"""Los barridos se lanzan al abrir la sesión, a lo sumo una vez por intervalo, y nunca frenan."""

import context_autosync
import barridos


def test_toca_si_nunca_corrio_o_pasó_el_intervalo(tmp_path):
    sello = tmp_path / "s"
    assert barridos.toca(sello, 1000.0)
    sello.touch()
    t = sello.stat().st_mtime
    assert not barridos.toca(sello, t + 10)
    assert barridos.toca(sello, t + barridos.INTERVALO_S + 1)


def test_lanzar_arranca_los_dos_barridos_desacoplado_y_sella(tmp_path, monkeypatch):
    monkeypatch.delenv("AWI_NO_BARRIDOS", raising=False)
    monkeypatch.setattr(barridos, "TMP", tmp_path)
    monkeypatch.setattr(barridos, "SELLO", tmp_path / "stamp")
    lanzados = []
    monkeypatch.setattr(barridos.subprocess, "Popen", lambda cmd, **kw: lanzados.append((cmd, kw)))

    assert barridos.lanzar() is True
    assert (tmp_path / "stamp").exists()
    assert lanzados[0][0][-1] == "run" and lanzados[0][1]["start_new_session"] is True
    assert barridos.lanzar() is False          # el sello evita la segunda
    assert len(lanzados) == 1


def test_barrer_corre_supabase_y_worktree_sweep(tmp_path, monkeypatch):
    monkeypatch.setattr(barridos, "TMP", tmp_path)
    monkeypatch.setattr(barridos, "LOG", tmp_path / "log")
    corridos = []
    monkeypatch.setattr(barridos.subprocess, "run", lambda cmd, **kw: corridos.append(cmd))

    assert barridos.barrer() == 0
    assert corridos[0][-1].endswith("supabase-sweep.py")
    assert corridos[1][-2:] == [str(barridos.Path(barridos.__file__).resolve().parent / "worktree.py"), "sweep"][-2:]


def test_un_barrido_que_falla_no_frena_al_otro(tmp_path, monkeypatch):
    monkeypatch.setattr(barridos, "TMP", tmp_path)
    monkeypatch.setattr(barridos, "LOG", tmp_path / "log")
    llamadas = []

    def run(cmd, **kw):
        llamadas.append(cmd)
        raise OSError("boom")

    monkeypatch.setattr(barridos.subprocess, "run", run)
    assert barridos.barrer() == 0
    assert len(llamadas) == 2


def test_lanzar_nunca_levanta(monkeypatch, tmp_path):
    monkeypatch.delenv("AWI_NO_BARRIDOS", raising=False)
    monkeypatch.setattr(barridos, "TMP", tmp_path)
    monkeypatch.setattr(barridos, "SELLO", tmp_path / "stamp")
    monkeypatch.setattr(barridos.subprocess, "Popen", lambda *a, **k: 1 / 0)
    assert barridos.lanzar() is False


def test_el_arranque_de_sesion_lanza_los_barridos(monkeypatch):
    llamado = []
    monkeypatch.setattr(context_autosync.barridos, "lanzar", lambda: llamado.append(1))
    monkeypatch.setattr(context_autosync, "correr", lambda modo: "")
    context_autosync.main(["x", "start"])
    assert llamado
