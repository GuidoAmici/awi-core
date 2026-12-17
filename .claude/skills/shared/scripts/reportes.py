#!/usr/bin/env python3
"""Reportes de cambios como markdown: día, sprint, trimestre y año.

Genérico: no lleva datos de ninguna org. Los reportes se escriben en
`<org>/agenda/reportes/` (ver REPORTES_SUBDIR en paths.py).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, time
from pathlib import Path
from zoneinfo import ZoneInfo


from paths import AWI_ROOT, ORGANIZATIONS_RELDIR, REPORTES_SUBDIR

TZ = ZoneInfo("America/Argentina/Buenos_Aires")


# ── Task 1: períodos ──────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Periodo:
    tipo: str
    clave: str
    desde: date
    hasta: date
    ruta_rel: str


def periodo_de(fecha: date, tipo: str) -> Periodo:
    if tipo == "dia":
        c = fecha.isoformat()
        return Periodo(tipo, c, fecha, fecha, f"diarios/{fecha.year}/{c}.md")
    if tipo == "sprint":
        anio, sem, _ = fecha.isocalendar()
        lunes = fecha - timedelta(days=fecha.weekday())
        c = f"{anio}-W{sem:02d}"
        return Periodo(tipo, c, lunes, lunes + timedelta(days=6), f"sprints/{c}.md")
    if tipo == "trimestre":
        t = (fecha.month - 1) // 3
        desde = date(fecha.year, t * 3 + 1, 1)
        sig = date(fecha.year + (t == 3), (t * 3 + 4 - 1) % 12 + 1, 1)
        c = f"{fecha.year}-T{t + 1}"
        return Periodo(tipo, c, desde, sig - timedelta(days=1), f"trimestres/{c}.md")
    if tipo == "anio":
        c = str(fecha.year)
        return Periodo(tipo, c, date(fecha.year, 1, 1), date(fecha.year, 12, 31), f"anios/{c}.md")
    raise ValueError(f"tipo de período desconocido: {tipo}")


def dias_de(p: Periodo) -> list[date]:
    return [p.desde + timedelta(days=i) for i in range((p.hasta - p.desde).days + 1)]


# ── Task 2: cambios desde git ─────────────────────────────────────────────────
@dataclass
class Cambio:
    repo: str
    sha: str
    fecha: datetime
    asunto: str
    pr: int | None
    url: str | None
    issues: list[tuple[int, str]] = field(default_factory=list)
    migraciones: list[str] = field(default_factory=list)


_PR_RE = (re.compile(r"Merge pull request #(\d+)"), re.compile(r"\(#(\d+)\)$"))
_MIG_RE = re.compile(r"^A\tsupabase/migrations/([^/\t]+\.sql)$")


_PREFIJO_MERGE = re.compile(r"^Merge pull request #\d+ from \S+\s*")
_RELEASE_PLEASE = re.compile(r"release-please--branches--")


def _titulo(asunto: str, cuerpo: str) -> str:
    """Título del PR sin exponer el login: primera línea del cuerpo, o el asunto sin prefijo."""
    for l in cuerpo.splitlines():
        if l.strip():
            return l.strip()
    return _PREFIJO_MERGE.sub("", asunto).strip() or asunto


def parsear_log(repo: str, owner: str, salida: str) -> list[Cambio]:
    cambios = []
    for bloque in salida.split("\x1e"):
        if not bloque.strip():
            continue
        if "\x1d" in bloque:
            cabecera, resto = bloque.split("\x1d", 1)
        else:
            cabecera, _, resto = bloque.partition("\n")
        partes = cabecera.split("\x1f")
        if len(partes) < 3:
            continue
        sha, iso, asunto = partes[0], partes[1], partes[2]
        cuerpo = partes[3] if len(partes) > 3 else ""
        if _RELEASE_PLEASE.search(asunto):
            continue
        pr = None
        for rx in _PR_RE:
            m = rx.search(asunto)
            if m:
                pr = int(m.group(1))
                break
        migs = [m.group(1) for l in resto.split("\n") if (m := _MIG_RE.match(l))]
        url = f"https://github.com/{owner}/{repo}/pull/{pr}" if pr else None
        cambios.append(Cambio(repo, sha, datetime.fromisoformat(iso),
                              _titulo(asunto, cuerpo), pr, url, [], migs))
    return cambios


def _existe_ref(repo_dir: Path, ref: str, run) -> bool:
    r = run(["git", "-C", str(repo_dir), "rev-parse", "--verify", "-q", ref],
            capture_output=True, text=True)
    return r.returncode == 0


def rama_prod(repo_dir: Path, run=subprocess.run) -> str | None:
    for rama in ("prod", "main"):
        if _existe_ref(repo_dir, f"origin/{rama}", run):
            return rama
    return None


def cambios_en_rama(repo_dir: Path, repo: str, owner: str, rama: str,
                    desde: date, hasta: date, run=subprocess.run) -> list[Cambio]:
    # Margen de un día a cada lado; el filtro exacto es por fecha local.
    since = datetime.combine(desde - timedelta(days=1), time(0, 0), TZ).isoformat()
    until = datetime.combine(hasta + timedelta(days=1), time(23, 59, 59), TZ).isoformat()
    r = run(["git", "-C", str(repo_dir), "log", "--first-parent", f"origin/{rama}",
             f"--since={since}", f"--until={until}",
             "--format=%x1e%H%x1f%cI%x1f%s%x1f%b%x1d", "--name-status", "--", "."],
            capture_output=True, text=True)
    if r.returncode != 0:
        return []
    return [c for c in parsear_log(repo, owner, r.stdout)
            if desde <= c.fecha.astimezone(TZ).date() <= hasta]


# ── Task 3: decisiones ────────────────────────────────────────────────────────
_DEC_RE = re.compile(r"^- \*\*(\d{2})/(\d{2})")


def decisiones_en(texto_estado: str, desde: date, hasta: date) -> list[str]:
    out, dentro = [], False
    for l in texto_estado.splitlines():
        if l.startswith("## "):
            dentro = l.strip() == "## Decisiones de Guido"
            continue
        if not dentro:
            continue
        m = _DEC_RE.match(l)
        if not m:
            continue
        d, mes = int(m.group(1)), int(m.group(2))
        anio = hasta.year
        if desde.year != hasta.year and (mes, d) > (hasta.month, hasta.day):
            anio = desde.year
        try:
            f = date(anio, mes, d)
        except ValueError:
            continue
        if desde <= f <= hasta:
            out.append(l[2:])
    return out


# ── Task 4: render y escritura ────────────────────────────────────────────────
@dataclass
class Datos:
    prod: list[Cambio]
    test: list[Cambio]
    decisiones: list[str]
    flags: list[dict]
    incidentes: list[str]


def vacio(d: Datos) -> bool:
    return not (d.prod or d.test or d.decisiones or d.flags or d.incidentes)


SECCIONES = ["Qué llegó a prod", "Qué llegó a test", "Migraciones aplicadas en prod",
             "Cambios de flags", "Incidentes", "Decisiones del período",
             "Plan del período siguiente"]


def _item(c: Cambio) -> list[str]:
    if c.pr and c.url:
        lin = [f"- [{c.repo}#{c.pr}]({c.url}) {c.asunto}"]
    else:
        lin = [f"- {c.repo} {c.sha[:7]} {c.asunto}"]
    for n, url in c.issues:
        lin.append(f"  - Cierra [{c.repo}#{n}]({url})")
    return lin


def _seccion(lineas: list[str]) -> list[str]:
    return lineas if lineas else ["Nada."]


def _frontmatter(p: Periodo, autor: str, generado: datetime, cont: dict) -> list[str]:
    return ["---", f"periodo: {p.tipo}", f"desde: {p.desde.isoformat()}",
            f"hasta: {p.hasta.isoformat()}", f"generado: {generado.isoformat()}",
            f"autor: {autor}"] + [f"{k}: {v}" for k, v in cont.items()] + ["---"]


def _cuerpo(secs: list[list[str]]) -> list[str]:
    out = []
    for titulo, lineas in zip(SECCIONES, secs):
        out += ["", f"## {titulo}", *_seccion(lineas)]
    return out


def render(p: Periodo, d: Datos, autor: str, generado: datetime) -> str:
    prod = [l for c in d.prod for l in _item(c)]
    test = [l for c in d.test for l in _item(c)]
    migs = [f"- {c.repo}: {m}" for c in d.prod for m in c.migraciones]
    flags = [f"- {f.get('clave')}: {f.get('antes')} → {f.get('despues')} ({f.get('en')})"
             for f in d.flags]
    inc = [f"- {i}" for i in d.incidentes]
    dec = [f"- {x}" for x in d.decisiones]
    cerrados = {(c.repo, n) for c in d.prod + d.test for n, _ in c.issues}
    cont = {"prs_prod": len([c for c in d.prod if c.pr]), "prs_test": len([c for c in d.test if c.pr]),
            "issues_cerrados": len(cerrados), "migraciones": len(migs),
            "flags": len(d.flags), "decisiones": len(d.decisiones)}
    lineas = _frontmatter(p, autor, generado, cont) + [f"", f"# Reporte {p.tipo} {p.clave}"]
    lineas += _cuerpo([prod, test, migs, flags, inc, dec, []])
    return "\n".join(lineas) + "\n"


def _seccion_de(texto: str, titulo: str) -> str | None:
    """Cuerpo de `## titulo` hasta el siguiente `## ` (o el final)."""
    m = re.search(rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)", texto, re.S | re.M)
    return m.group(1) if m else None


def _reemplazar_seccion(texto: str, titulo: str, cuerpo: str) -> str:
    return re.sub(rf"(^## {re.escape(titulo)}\n)(.*?)(?=^## |\Z)",
                  lambda m: m.group(1) + cuerpo, texto, count=1, flags=re.S | re.M)


def _sin_generado(texto: str) -> str:
    return re.sub(r"^generado: .*\n", "", texto, flags=re.M)


_CONSERVADAS_SIN_EXTRA = ("Cambios de flags", "Incidentes")


def escribir(ruta: Path, contenido: str, conservar_extra: bool = False) -> bool:
    """Escribe el reporte. Conserva siempre el Plan escrito a mano; con
    `conservar_extra`, también flags e incidentes (y su contador) del archivo previo."""
    if ruta.exists():
        previo = ruta.read_text()
        for t in ("Plan del período siguiente",) + (_CONSERVADAS_SIN_EXTRA if conservar_extra else ()):
            cuerpo = _seccion_de(previo, t)
            if cuerpo is not None and _seccion_de(contenido, t) is not None:
                contenido = _reemplazar_seccion(contenido, t, cuerpo)
        if conservar_extra:
            m = re.search(r"^flags: .*$", previo, re.M)
            if m:
                contenido = re.sub(r"^flags: .*$", m.group(0), contenido, count=1, flags=re.M)
        if _sin_generado(previo) == _sin_generado(contenido):
            return False
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido)
    return True


# ── Task 5: agregador ─────────────────────────────────────────────────────────
_CONTADORES = ["prs_prod", "prs_test", "issues_cerrados", "migraciones", "flags", "decisiones"]


def _parsear_reporte(texto: str):
    fm, cuerpo = {}, texto
    if texto.startswith("---\n"):
        _, f, cuerpo = texto.split("---\n", 2)
        for l in f.splitlines():
            k, _, v = l.partition(": ")
            fm[k] = v
    secs, actual = {}, None
    for l in cuerpo.splitlines():
        if l.startswith("## "):
            actual = l[3:].strip()
            secs[actual] = []
        elif actual and l.strip() and l.strip() != "Nada.":
            secs[actual].append(l)
    return fm, secs


def agregar(raiz_reportes: Path, p: Periodo, autor: str = "awi",
            generado: datetime | None = None) -> str | None:
    generado = generado or datetime.now(TZ)
    totales = {k: 0 for k in _CONTADORES}
    secs = {s: [] for s in SECCIONES}
    hay = False
    for dia in dias_de(p):
        f = raiz_reportes / periodo_de(dia, "dia").ruta_rel
        if not f.exists():
            continue
        hay = True
        fm, ss = _parsear_reporte(f.read_text())
        for k in _CONTADORES:
            try:
                totales[k] += int(fm.get(k, 0))
            except ValueError:
                pass
        for s in SECCIONES[:-1]:
            for l in ss.get(s, []):
                if l not in secs[s] or l.startswith("  "):
                    secs[s].append(l)
    if not hay:
        return None
    # Los contadores distintos (issues cerrados) se recalculan sin repetir.
    cierres = {re.search(r"\[([^\]]+)\]", l).group(1) for l in secs[SECCIONES[0]] + secs[SECCIONES[1]]
               if l.startswith("  - Cierra")}
    totales["issues_cerrados"] = len(cierres)
    lineas = _frontmatter(p, autor, generado, totales) + ["", f"# Reporte {p.tipo} {p.clave}"]
    lineas += _cuerpo([secs[s] for s in SECCIONES[:-1]] + [[]])
    return "\n".join(lineas) + "\n"


# ── Task 6: CLI ───────────────────────────────────────────────────────────────
def issues_cerrados(owner: str, repo: str, pr: int, run=subprocess.run) -> list[tuple[int, str]]:
    r = run(["gh", "pr", "view", str(pr), "-R", f"{owner}/{repo}",
             "--json", "closingIssuesReferences"], capture_output=True, text=True)
    if r.returncode != 0:
        return []
    try:
        refs = json.loads(r.stdout).get("closingIssuesReferences", [])
        return [(i["number"], i.get("url") or f"https://github.com/{owner}/{repo}/issues/{i['number']}")
                for i in refs]
    except (ValueError, KeyError, TypeError):
        return []


def _owner(url: str) -> str:
    m = re.search(r"github\.com[/:]([^/]+)/", url)
    return m.group(1) if m else ""


def datos_del_dia(org_dir: Path, dia: date, extra: dict, run=subprocess.run) -> Datos:
    cb = json.loads((org_dir / "codebases.json").read_text())
    prod, test = [], []
    for nombre, info in cb.items():
        rd = org_dir / "codebase" / nombre
        if not rd.is_dir():
            print(f"aviso: {nombre} no está clonado; se saltea", file=sys.stderr)
            continue
        owner = _owner(info.get("url", ""))
        rp = rama_prod(rd, run)
        if rp is None:
            print(f"aviso: {nombre} sin origin/prod ni origin/main; se saltea", file=sys.stderr)
            continue
        cs = cambios_en_rama(rd, nombre, owner, rp, dia, dia, run)
        for c in cs:
            if c.pr:
                c.issues = issues_cerrados(owner, nombre, c.pr, run)
        prod += cs
        if _existe_ref(rd, "origin/test", run):
            ct = cambios_en_rama(rd, nombre, owner, "test", dia, dia, run)
            vistos = {c.pr for c in prod if c.pr and c.repo == nombre}
            ct = [c for c in ct if not (c.pr and c.pr in vistos)]
            for c in ct:
                if c.pr:
                    c.issues = issues_cerrados(owner, nombre, c.pr, run)
            test += ct
    estado = org_dir / "agenda" / "estado.md"
    dec = decisiones_en(estado.read_text(), dia, dia) if estado.exists() else []
    return Datos(prod, test, dec, extra.get("flags", []), extra.get("incidentes", []))


def _autor(run=subprocess.run) -> str:
    r = run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else "desconocido"


def _emitir(org_dir: Path, raiz: Path, p: Periodo, contenido: str | None,
            conservar_extra: bool = False) -> None:
    if contenido is None:
        return
    ruta = raiz / p.ruta_rel
    if escribir(ruta, contenido, conservar_extra):
        print(f"escrito {ruta.relative_to(org_dir)}")


def _generar_dia(org_dir, raiz, dia, extra, autor, conservar_extra=False):
    d = datos_del_dia(org_dir, dia, extra)
    if vacio(d):
        return
    p = periodo_de(dia, "dia")
    _emitir(org_dir, raiz, p, render(p, d, autor, datetime.now(TZ)), conservar_extra)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="reportes")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generar")
    g.add_argument("--org", required=True); g.add_argument("--fecha", required=True)
    g.add_argument("--extra")
    a = sub.add_parser("agregar")
    a.add_argument("--org", required=True); a.add_argument("--fecha", required=True)
    a.add_argument("--periodo", required=True, choices=["sprint", "trimestre", "anio"])
    r = sub.add_parser("retroactivo")
    r.add_argument("--org", required=True); r.add_argument("--desde", required=True)
    r.add_argument("--hasta", required=True)
    for sp in (g, a, r):
        sp.add_argument("--raiz", help="raíz de AWI (por defecto, la de esta instalación)")
    args = ap.parse_args(argv)

    raiz_awi = Path(args.raiz) if args.raiz else AWI_ROOT
    if not (raiz_awi / ORGANIZATIONS_RELDIR).is_dir():
        print(f"error: --raiz {raiz_awi} no tiene {ORGANIZATIONS_RELDIR}", file=sys.stderr)
        return 2
    org_dir = raiz_awi / ORGANIZATIONS_RELDIR / args.org
    if not org_dir.is_dir():
        print(f"error: la org {args.org} no existe en {raiz_awi / ORGANIZATIONS_RELDIR}", file=sys.stderr)
        return 2
    raiz = org_dir / REPORTES_SUBDIR
    autor = _autor()

    if args.cmd == "generar":
        extra = {}
        if args.extra:
            try:
                extra = json.loads(Path(args.extra).read_text())
            except OSError as e:
                print(f"error: no se pudo leer --extra {args.extra}: {e.strerror}", file=sys.stderr)
                return 2
            except ValueError as e:
                print(f"error: --extra {args.extra} no es JSON válido: {e}", file=sys.stderr)
                return 2
            if not isinstance(extra, dict):
                print(f"error: --extra {args.extra} debe ser un objeto JSON", file=sys.stderr)
                return 2
        _generar_dia(org_dir, raiz, date.fromisoformat(args.fecha), extra, autor, not args.extra)
    elif args.cmd == "agregar":
        p = periodo_de(date.fromisoformat(args.fecha), args.periodo)
        _emitir(org_dir, raiz, p, agregar(raiz, p, autor))
    else:
        desde, hasta = date.fromisoformat(args.desde), date.fromisoformat(args.hasta)
        dia = desde
        while dia <= hasta:
            _generar_dia(org_dir, raiz, dia, {}, autor, True)
            dia += timedelta(days=1)
        # Agregados que el rango completa (o toca): cada período cuyo fin cae en el rango.
        for tipo in ("sprint", "trimestre", "anio"):
            vistos, dia = set(), desde
            while dia <= hasta:
                p = periodo_de(dia, tipo)
                if p.clave not in vistos:
                    vistos.add(p.clave)
                    if p.hasta <= hasta:
                        _emitir(org_dir, raiz, p, agregar(raiz, p, autor))
                dia = max(dia + timedelta(days=1), p.hasta + timedelta(days=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
