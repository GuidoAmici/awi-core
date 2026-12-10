#!/usr/bin/env python3
"""Mide cuánto tiempo llevó cada ítem de un tablero de GitHub Projects y lo escribe en sus campos.

Para cada issue o PR del tablero junta los momentos de trabajo: los commits (fecha de autor) de los
PRs que lo cierran o lo mencionan, y la apertura, las revisiones y el merge de esos PRs. Dos momentos
separados por menos de UMBRAL minutos son la misma sesión de trabajo; cada sesión suma además
ARRANQUE minutos por el trabajo previo al primer commit. Con eso:

- «Trabajo activo (h)»: la suma de las sesiones.
- «Pausas (h)»: lo que va del primer al último momento, menos el trabajo activo.
- «Inicio real» y «Fin real»: el primer momento y el cierre (o el merge, si es un PR).

Es una aproximación por commits: el trabajo que no deja commits (pensar, revisar a mano, esperar CI)
no se ve. Uso: tiempos_tablero.py <número de proyecto> [--owner GuidoAmici] [--seco]
"""
import argparse
import datetime as dt
import json
import subprocess

UMBRAL = dt.timedelta(minutes=45)
ARRANQUE = dt.timedelta(minutes=15)

CONSULTA_ITEMS = """
query($owner:String!, $n:Int!, $cursor:String) {
  user(login:$owner) { projectV2(number:$n) {
    id
    fields(first:50) { nodes { ... on ProjectV2FieldCommon { id name } } }
    items(first:100, after:$cursor) { pageInfo { hasNextPage endCursor } nodes {
      id
      content {
        __typename
        ... on Issue { number closedAt repository { nameWithOwner }
          timelineItems(first:50, itemTypes:[CROSS_REFERENCED_EVENT, CONNECTED_EVENT]) { nodes {
            ... on CrossReferencedEvent { source { ... on PullRequest { number repository { nameWithOwner } } } }
            ... on ConnectedEvent { subject { ... on PullRequest { number repository { nameWithOwner } } } } } }
          closedByPullRequestsReferences(first:20) { nodes { number repository { nameWithOwner } } } }
        ... on PullRequest { number mergedAt closedAt repository { nameWithOwner } }
      } } } } } }
"""

CONSULTA_PR = """
query($owner:String!, $repo:String!, $n:Int!) {
  repository(owner:$owner, name:$repo) { pullRequest(number:$n) {
    createdAt mergedAt
    commits(first:250) { nodes { commit { authoredDate } } }
    reviews(first:50) { nodes { submittedAt } } } } }
"""


def gql(query, **vars_):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in vars_.items():
        if v is None:
            continue
        args += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    return json.loads(subprocess.run(args, check=True, capture_output=True, text=True).stdout)["data"]


def fecha(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def momentos_pr(repo_nwo, numero, cache):
    if (repo_nwo, numero) in cache:
        return cache[(repo_nwo, numero)]
    owner, repo = repo_nwo.split("/")
    pr = gql(CONSULTA_PR, owner=owner, repo=repo, n=numero)["repository"]["pullRequest"]
    ts = [fecha(pr["createdAt"]), fecha(pr["mergedAt"])]
    ts += [fecha(c["commit"]["authoredDate"]) for c in pr["commits"]["nodes"]]
    ts += [fecha(r["submittedAt"]) for r in pr["reviews"]["nodes"]]
    cache[(repo_nwo, numero)] = [t for t in ts if t]
    return cache[(repo_nwo, numero)]


def medir(ts):
    ts = sorted(set(ts))
    if not ts:
        return None
    activo, inicio_sesion, previo = dt.timedelta(), ts[0], ts[0]
    for t in ts[1:]:
        if t - previo > UMBRAL:
            activo += (previo - inicio_sesion) + ARRANQUE
            inicio_sesion = t
        previo = t
    activo += (previo - inicio_sesion) + ARRANQUE
    total = ts[-1] - ts[0] + ARRANQUE
    return ts[0], ts[-1], activo, max(total - activo, dt.timedelta())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proyecto", type=int)
    ap.add_argument("--owner", default="GuidoAmici")
    ap.add_argument("--seco", action="store_true", help="mostrar sin escribir")
    a = ap.parse_args()

    items, cursor, proyecto = [], None, None
    while True:
        p = gql(CONSULTA_ITEMS, owner=a.owner, n=a.proyecto, cursor=cursor)["user"]["projectV2"]
        proyecto = proyecto or p
        items += p["items"]["nodes"]
        if not p["items"]["pageInfo"]["hasNextPage"]:
            break
        cursor = p["items"]["pageInfo"]["endCursor"]
    campos = {f["name"]: f["id"] for f in proyecto["fields"]["nodes"] if f}
    cache = {}
    for it in items:
        c = it["content"] or {}
        if c.get("__typename") == "PullRequest":
            prs = [(c["repository"]["nameWithOwner"], c["number"])]
            fin = fecha(c.get("mergedAt") or c.get("closedAt"))
        elif c.get("__typename") == "Issue":
            prs = {(n["repository"]["nameWithOwner"], n["number"]) for n in c["closedByPullRequestsReferences"]["nodes"]}
            for n in c["timelineItems"]["nodes"]:
                pr = (n or {}).get("source") or (n or {}).get("subject")
                if pr and pr.get("number"):
                    prs.add((pr["repository"]["nameWithOwner"], pr["number"]))
            fin = fecha(c.get("closedAt"))
        else:
            continue
        ts = [t for nwo, n in prs for t in momentos_pr(nwo, n, cache)]
        m = medir(ts)
        nombre = f'{c["repository"]["nameWithOwner"].split("/")[1]}#{c["number"]}'
        if not m:
            print(f"{nombre}: sin commits ni PRs, queda sin medir")
            continue
        inicio, _, activo, pausas = m
        horas = lambda d: round(d.total_seconds() / 3600, 1)
        print(f"{nombre}: inicio {inicio:%d/%m %H:%M} · activo {horas(activo)} h · pausas {horas(pausas)} h"
              + (f" · fin {fin:%d/%m}" if fin else ""))
        if a.seco:
            continue
        valores = {"Trabajo activo (h)": ("number", horas(activo)), "Pausas (h)": ("number", horas(pausas)),
                   "Inicio real": ("date", inicio.date().isoformat())}
        if fin:
            valores["Fin real"] = ("date", fin.date().isoformat())
        for campo, (tipo, valor) in valores.items():
            if campo in campos:
                subprocess.run(["gh", "project", "item-edit", "--id", it["id"], "--project-id", proyecto["id"],
                                "--field-id", campos[campo], f"--{tipo}", str(valor)],
                               check=True, capture_output=True)


if __name__ == "__main__":
    main()
