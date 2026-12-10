"""Las skills de AWI: el prefijo `awi:` y que lo que nombran exista.

El menú de `/` toma el nombre del directorio (ADR 0027), así que un directorio mal
nombrado es una skill fuera del grupo, sin ningún error que lo avise.
"""
import re

import pytest

from paths import AWI_ROOT

SKILLS = AWI_ROOT / ".claude/skills"
ARCHIVOS = sorted(SKILLS.glob("*/SKILL.md"))

#: Nombres que un corte reemplazó por varias skills: un `/awi:org` que sobreviva en
#: un doc manda a un comando que no existe.
PARTIDAS = {
    "awi:break", "awi:triage",
    "awi:check-index", "awi:reindex", "awi:layer-index", "awi:submodule-toggle",
    # Fusionadas en `awi:user`, `awi:org`, `awi:repo` e `awi:init` (ADR 0030).
    "awi:user-create", "awi:user-login", "awi:user-logout", "awi:user-switch", "awi:user-prefs",
    "awi:org-new", "awi:org-import", "awi:repo-toggle", "awi:repo-status", "awi:introduction",
}

#: Narran lo que había: reescribirlos es perder el registro.
HISTORICOS = ("docs/adr/", "info/", "CHANGELOG.md", "docs/medir-antes-de-borrar.md", "tests/")

ENLACE = re.compile(r"\]\((\.\.?/[^)#\s]+)")
RUTA_SKILL = re.compile(r"\.claude/skills/(awi:[a-z-]+)/scripts/([\w.-]+\.py)")


def documentos():
    for carpeta in (".claude", "_system", "docs", "plugins"):
        yield from (AWI_ROOT / carpeta).rglob("*.md")
    yield from AWI_ROOT.glob("*.md")
    yield from SKILLS.rglob("*.py")
    yield from (AWI_ROOT / ".claude/hooks").glob("*.py")


def vivos():
    for ruta in documentos():
        relativa = ruta.relative_to(AWI_ROOT).as_posix()
        if ".claude/tmp/" not in relativa and ".claude/worktrees/" not in relativa and not relativa.startswith(HISTORICOS):
            yield relativa, ruta.read_text(encoding="utf-8", errors="replace")


def test_hay_skills():
    assert ARCHIVOS


@pytest.mark.parametrize("archivo", ARCHIVOS, ids=lambda a: a.parent.name)
def test_el_directorio_lleva_el_prefijo_y_el_nombre_lo_repite(archivo):
    directorio = archivo.parent.name
    assert directorio.startswith("awi:")
    assert re.search(rf"^name: {re.escape(directorio)}$", archivo.read_text(encoding="utf-8"), re.M)


@pytest.mark.parametrize(
    "archivo",
    ARCHIVOS + sorted((SKILLS / "shared/references").glob("*.md")),
    ids=lambda a: a.parent.name + "/" + a.name,
)
def test_los_enlaces_relativos_resuelven(archivo):
    for destino in ENLACE.findall(archivo.read_text(encoding="utf-8")):
        assert (archivo.parent / destino).exists(), destino


def test_ningun_documento_nombra_una_skill_que_se_partio():
    nombres = "|".join(map(re.escape, PARTIDAS))
    patron = re.compile(rf"(?<![\w./:@-])/({nombres})(?![\w-])")
    encontrados = [(r, m.group(0)) for r, t in vivos() for m in patron.finditer(t)]
    assert not encontrados, encontrados


def test_los_scripts_que_se_nombran_existen():
    faltan = [
        (r, m.group(0))
        for r, t in vivos()
        for m in RUTA_SKILL.finditer(t)
        if not (SKILLS / m.group(1) / "scripts" / m.group(2)).exists()
    ]
    assert not faltan, faltan


def test_toda_skill_figura_en_la_tabla():
    tabla = (AWI_ROOT / "_system/_agentic-workflow-integrator/tables/skills.md").read_text(encoding="utf-8")
    faltan = [a.parent.name for a in ARCHIVOS if f"`/{a.parent.name}" not in tabla]
    assert not faltan, faltan
