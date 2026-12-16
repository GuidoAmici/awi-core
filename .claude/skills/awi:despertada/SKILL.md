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
5. **Llenar los lugares libres.** Si trabajan menos de `subagentes-max` subagentes, despachá los que falten: primero el foco y, si el foco está trabado (esperando al operador, sin definición, sin datos), issues `ready-for-agent` de los codebases de la org, `priority:high` primero, sin PR abierto y sin dos trabajadores sobre los mismos archivos. Esperar una respuesta del operador frena ese hilo, no la despertada: una despertada que termina con lugares libres y issues listos es una despertada fallida. El brief le pide al trabajador que verifique primero que el issue siga vigente, y que si no lo está lo comente y pare.
6. **Mergear a la rama de integración** (`rama-de-integracion`, hoy `test`) lo que tenga CI y Gate en verde y la revisión sin hallazgos: `gh pr merge N --merge --match-head-commit <sha>`. Lo que choca con una gate de prod no se mergea sin el OK que `estado.md` pida.
7. **Cerrar.** Bajá el Supabase local que hayas levantado (`supabase stop --workdir <codebase>`), actualizá `estado.md` (foco, hilos con su edad, preguntas con su número, decisiones nuevas con fecha, `actualizado`) y publicalo: `python3 .claude/skills/shared/scripts/context_sync.py push --repo <org> --message "docs(<org>): estado de la despertada"`.
8. **Reporte corto**, en la forma de `answerable`. Si nada cambió desde la última despertada, una línea, que dice también cuántos subagentes quedaron trabajando y en qué. Las preguntas nuevas llevan el número de `proxima-pregunta`, que subís en `estado.md`.

## Formato de `estado.md`

Frontmatter: `org`, `actualizado`, `despertada-intervalo`, `despertada-en-cola`, `subagentes-max`, `rama-de-integracion`, `proxima-pregunta`. Cuerpo, en este orden: **Reglas de la despertada** (lo que el hook no cubre), **Foco**, **Hilos abiertos** (con desde cuándo), **Preguntas abiertas** y **Decisiones de Guido** (con fecha). Sin fecha en el nombre: es un estado vivo, no un handoff. Ejemplo: `_data/organizations/newhaze/agenda/estado.md`.

## Guardas de una org nueva

`<org>/.awi/guardas.json` con `{"reglas": [{"id", "patron", "motivo", "salvo_rama"}], "gh_repos": [...]}`; el formato completo está en el docstring de `guardas_org.py`.
