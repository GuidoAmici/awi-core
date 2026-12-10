---
status: propuesto
date: 2026-12-09
---

# Lo que se carga siempre es lo que se usa siempre

> **Estado: propuesto (2026-12-09).** Lo pidió el operador («reducir el bloat sin miedo»). Pasa a aceptado al mergear el PR.

**Qué quiero:** que cada sesión de AWI arranque con menos contexto fijo, sin perder ninguna regla viva.
**Qué querés que haga:** revisar el PR y decidir las dos preguntas abiertas de abajo.
**Qué obtiene:** ~6,3 KB menos por sesión (de ~22,5 KB a ~16,2 KB, un 28 %), y cada regla en un solo lugar.
**Por qué vale la pena:** el contexto fijo se paga en cada sesión y en cada subagente, y los subagentes fueron un tercio del uso.

## Qué entra en cada sesión

| Qué | Antes | Después |
|---|---:|---:|
| `CLAUDE.md` | 8 545 B | 5 892 B |
| `answerable.md` (hook `SessionStart` del plugin) | 7 077 B | 7 077 B |
| Nombre y descripción de las skills de `.claude/skills/` | 6 546 B (38) | 2 885 B (37) |
| Nombre y descripción de `.claude/agents/` | ~380 B | ~380 B |
| `context_autosync.py start` (variable, una línea por repo movido) | 0–300 B | 0–300 B |
| **Total** | **~22,5 KB** | **~16,2 KB** |

`PreCompact` y `SessionStart (compact)` imprimen ~1,5 KB sólo cuando se compacta; no cambiaron. Los `docs/agents/*.md` no se cargan solos: se leen cuando `CLAUDE.md` los nombra para la situación.

## La decisión

**`CLAUDE.md` trae sólo lo que se usa en cada sesión.** Lo situacional queda en una línea con su enlace, y el detalle vive en un solo doc:

- Docker caído y el Supabase local pasan a una sección corta, «Lo que levantás lo manejás vos». La regla entera de bajar el stack se mudó a [`worktrees-paralelos.md`](../agents/worktrees-paralelos.md#que-no-se-acumulen), donde ya estaba el barrido.
- «Contexto compartido» queda en un párrafo; la tabla de momentos y los hooks siguen en [`contexto-compartido.md`](../agents/contexto-compartido.md).
- Las siete secciones de «Agent skills» se volvieron filas de la tabla «Dónde está cada regla», que ya era el índice de referencia.

**Las descripciones de las skills son una línea con el disparador.** Se carga la de cada skill en cada sesión, así que no repiten el cuerpo, y el `Usage:` pasa al campo `argument-hint`.

**Lo muerto se borra:** `awi:write-a-skill` no tiene una invocación registrada, enlaza un `REFERENCE.md` que no existe y la cubren dos plugins habilitados (`mattpocock-skills:writing-for-agents`, `superpowers:writing-skills`).

**Una regla, un lugar; un tema, un doc:** [`delegacion.md`](../agents/delegacion.md) decía dos veces cómo vuelve el informe del subagente, con reglas distintas, y queda una. [`docker-wsl.md`](../agents/docker-wsl.md) mezclaba levantar Docker con compactar los discos de WSL, que pasan a [`discos-wsl.md`](../agents/discos-wsl.md).

## Lo que no se tocó, y por qué

- **Las skills partidas por el [ADR 0027](0027-las-skills-se-llaman-awi-por-su-directorio.md)** (`repo-status`/`repo-toggle`, `index-audit`/`index-fix`) no se fusionaron: «una skill, un trabajo» es una decisión aceptada hace un mes. Fusionarlas ahorraría ~130 B.
- **`answerable.md`** es la norma de forma y se usa en cada respuesta. Ya se separó de su detalle en el [ADR 0022](0022-las-reglas-de-forma-son-un-plugin-y-las-de-awi-son-claude-md.md).
- **Las copias de skills de `mattpocock/skills`** (`awi:grill-with-docs`, `awi:improve-codebase-architecture`, `awi:to-issues`, `awi:to-prd`, `awi:zoom-out`) divergieron del upstream y `awi:grill-triage` depende de una; reemplazarlas por el plugin es otra decisión.
- **`disable-model-invocation`** en las skills que sólo invoca el operador sacaría sus descripciones del contexto (~1,5 KB más), pero el modelo dejaría de poder abrirlas desde lenguaje natural.

## Consecuencias

- Una regla nueva entra a `CLAUDE.md` sólo si aplica en cada sesión; si no, va al doc del tema y suma una fila a la tabla.
- Los enlaces a `docker-wsl.md` por la compactación de discos ahora apuntan a `discos-wsl.md`.
