---
status: Superseded
superseded-by: 0030-una-skill-por-tema-con-subcomandos.md
---

# Las skills se llaman `awi:` por su directorio, y cada una hace una sola cosa

> **Estado: supersedido por el [ADR 0030](0030-una-skill-por-tema-con-subcomandos.md) (2026-12-10),
> en lo de «una skill, un trabajo».** Sigue vigente que el prefijo `awi:` sale del nombre del
> directorio; ya no lo está la regla de partir cada tema en una skill por operación.
> Aceptado el 2026-11-05: lo pidió el operador, que eligió el mecanismo con el costo a la vista.

## El problema

Las skills de AWI se mezclaban en el menú de `/` con las de todos los plugins, sin nada que las agrupara. Las de un plugin salen como `plugin:skill`; las de proyecto, sin prefijo. Además, varias skills resolvían más de un trabajo: `/awi-user` era un menú de cinco operaciones, `/awi-org` preguntaba si crear o importar, y `/break` y `/break back` eran dos comandos en uno. Y tres skills de índices hacían casi lo mismo, dos de ellas sobre rutas que ya no existen.

## Decisiones

**El prefijo sale del nombre del directorio: `.claude/skills/awi:today/`.** El menú muestra el nombre del directorio; poner `awi:today` sólo en el `name` del frontmatter no alcanza. Se comprobó con Claude Code 2.1.260: el menú lo muestra y se invoca tanto a mano como por el modelo.

**Se descartó convertir AWI en un plugin `awi`,** que es la forma documentada. Un plugin de marketplace se copia a un cache y no trae lo que está afuera de su carpeta, y acá los scripts se ubican desde `AWI_ROOT` y comparten `shared/` (111 referencias). Además, el harness dejaría de actualizarse con `/awi:update`. La pregunta de si AWI entero es un plugin, que el [ADR 0022](0022-las-reglas-de-forma-son-un-plugin-y-las-de-awi-son-claude-md.md) dejó abierta, sigue abierta.

**Una skill, un trabajo.** Lo que varias comparten va a `.claude/skills/shared/references/`, que no es una skill y se carga sólo cuando se la sigue.

| Antes | Después |
|---|---|
| `awi-org` | `awi:org-new`, `awi:org-import` |
| `awi-user`, `awi-user-login`, `awi-user-create` | `awi:user-login`, `awi:user-create`, `awi:user-switch`, `awi:user-logout`, `awi:user-prefs` |
| `today`, `today-start`, `today-end` | `awi:today` (detecta el estado y deriva), `awi:today-start`, `awi:today-plan`, `awi:today-end` |
| `break` | `awi:break-start`, `awi:break-end` |
| `triage` | `awi:triage-list`, `awi:triage-issue`, `awi:triage-override` |
| `grill-with-docs` | `awi:grill-with-docs`, `awi:grill-triage` |
| `awi-submodule-toggle` | `awi:repo-toggle`, `awi:repo-status` |
| `check-index`, `reindex`, `awi-layer-index` | `awi:index-audit`, `awi:index-fix` |

Se saca el `awi-` repetido (`awi:update`, no `awi:awi-update`) y `awi-initialize` pasa a `awi:init`. `awi:repo-*` reemplaza a `submodule` porque el [ADR 0009](0009-manifiestos-json-en-lugar-de-submodulos.md) eliminó esa palabra.

## Consecuencias

- **AWI deja de poder clonarse en Windows nativo:** NTFS no admite `:` en un nombre de archivo. Linux, macOS y WSL siguen funcionando.
- **El mecanismo no está documentado.** La documentación de Claude Code no dice si `:` vale en el nombre de una skill de proyecto, así que una versión futura podría rechazarlo. La salida es renombrar los directorios, y `tests/test_skills_namespace.py` marca cuáles son.
- **Los comandos viejos dejan de existir:** `/today` pasa a ser `/awi:today`.
- **El registro de uso se corta en un nombre nuevo:** `command-log.jsonl` conserva las entradas viejas con su nombre de entonces.
- Los ADRs, el `CHANGELOG` e `info/` siguen nombrando las skills viejas: narran lo que había.
