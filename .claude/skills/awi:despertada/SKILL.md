---
name: awi:despertada
description: Resumes an org's scheduled work from its estado.md and reports short.
argument-hint: "<org>"
---

# /awi:despertada — Retomar el trabajo de una org

El prompt de cada cron de despertada es sólo `/awi:despertada <org>`. El protocolo vive acá y el estado vive en `_data/organizations/<org>/agenda/estado.md`; ningún prompt los reescribe.

Las prohibiciones de prod **no están en este texto**: las frena el hook `guardas-org.py` desde `<org>/.awi/guardas.json` (código en `.claude/skills/shared/scripts/guardas_org.py`). Si un comando lo frena, no lo esquives: devolvelo como pregunta.

## Pasos

1. **Cola de despertadas.** `CronList`. La org declara en el frontmatter de `estado.md` cuántas quiere en cola (`despertada-en-cola`, hoy 6) y cada cuánto (`despertada-intervalo`). Si hay menos, `CronCreate` las que falten, cada una con el prompt `/awi:despertada <org>`, espaciadas por ese intervalo.
2. **Leer `estado.md`.** Foco, hilos abiertos, preguntas abiertas y decisiones. Lo que está en una decisión no se vuelve a preguntar. Sin `estado.md` para esa org, parás: es una pregunta para el operador.
3. **Pedidos con la etiqueta `revisar`, primero.** Buscalos en los repos de la org (`codebases.json` y el repo de la org): `gh search issues --label revisar --state open --owner <dueño>`. Cada uno se atiende antes que el resto del foco.
4. **Retomar subagentes cortados.** Mirá los que quedaron a medias (límite de uso, sesión cerrada) y seguilos con `SendMessage` a su id; no despaches un duplicado. Tope de subagentes a la vez: `subagentes-max`. Los subagentes no lanzan al `revisor`: lo lanzás vos.
5. **Mergear a la rama de integración** (`rama-de-integracion`, hoy `test`) lo que tenga CI y Gate en verde y la revisión sin hallazgos: `gh pr merge N --merge --match-head-commit <sha>`. Lo que choca con una gate de prod no se mergea sin el OK que `estado.md` pida.
6. **Cerrar.** **Reportes de cambios.** La primera despertada después de las 06:00 corre `python3 .claude/skills/shared/scripts/reportes.py generar --org <org> --fecha <ayer> --extra <archivo.json>`. `--extra` es la **ruta de un archivo `.json`** (no el JSON en línea) con `{"flags": [...], "incidentes": [...]}`; lleva los cambios de `feature_flags_auditoria` de ayer, leídos en sólo lectura. Después escribí a mano la sección `## Plan del período siguiente` del diario de ayer con el plan de las próximas 24 h. Además, si hoy es lunes, corré `agregar --periodo sprint --fecha <ayer>` sobre la semana pasada; si es el primer día de un trimestre (1/1, 1/4, 1/7, 1/10), `agregar --periodo trimestre --fecha <ayer>`, que agrega el trimestre anterior, y si es el 1/1, `agregar --periodo anio --fecha <ayer>`, que agrega el año anterior. Cada agregado lleva su plan del período siguiente, escrito a mano. Los reportes quedan en `agenda/reportes/` de la org y se publican con el push de abajo. Bajá el Supabase local que hayas levantado (`supabase stop --workdir <codebase>`), actualizá `estado.md` (foco, hilos con su edad, preguntas con su número, decisiones nuevas con fecha, `actualizado`) y publicalo: `python3 .claude/skills/shared/scripts/context_sync.py push --repo <org> --message "docs(<org>): estado de la despertada"`.
7. **Reporte corto**, en la forma de `answerable`. Si nada cambió desde la última despertada, una línea. Las preguntas nuevas llevan el número de `proxima-pregunta`, que subís en `estado.md`.

## Formato de `estado.md`

Frontmatter: `org`, `actualizado`, `despertada-intervalo`, `despertada-en-cola`, `subagentes-max`, `rama-de-integracion`, `proxima-pregunta`. Cuerpo, en este orden: **Reglas de la despertada** (lo que el hook no cubre), **Foco**, **Hilos abiertos** (con desde cuándo), **Preguntas abiertas** y **Decisiones de Guido** (con fecha). Sin fecha en el nombre: es un estado vivo, no un handoff. Ejemplo: `_data/organizations/newhaze/agenda/estado.md`.

## Guardas de una org nueva

`<org>/.awi/guardas.json` con `{"reglas": [{"id", "patron", "motivo", "salvo_rama"}], "gh_repos": [...]}`; el formato completo está en el docstring de `guardas_org.py`.
