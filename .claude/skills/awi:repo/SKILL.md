---
name: awi:repo
description: Shows which AWI repos are on or off, and turns one on or off.
argument-hint: "[nombre|org/codebase] [on|off]"
---

# /awi:repo — Qué hay en disco

Lo que el operador quiere en disco queda en su `user-submodules.json`; los codebases salen del `codebases.json` de cada org y no necesitan registro. Todo corre con `.claude/skills/shared/scripts/toggle_repo.py`, que tiene tests.

## Sin argumentos: estado

```bash
python3 .claude/skills/shared/scripts/toggle_repo.py status
```

Mostrá la salida tal cual.

## Con un nombre: prender o apagar

`<nombre>` es una org o un repo de sistema; `<org>/<codebase>` es un codebase suelto.

- `on` o `off` explícito: `toggle_repo.py enable <nombre>` o `disable <nombre>`.
- Sin `on`/`off`: mirá el estado con `status` y poné el contrario.

**Prender** sólo registra la elección: después corré `/awi:init` para clonarlo. **Apagar** no borra el directorio (nada de acá es un submódulo, ver [ADR 0009](../../../docs/adr/0009-manifiestos-json-en-lugar-de-submodulos.md)): antes de apagar un repo de contexto, publicalo con `context_sync.py push --repo <nombre>`; borrar la carpeta, si hace falta, es decisión del operador.

Un codebase personal (código propio, sin org) se declara con `"type": "codebase"` y `path` bajo `_data/users/<github-id>/codebase/` ([ADR 0032](../../../docs/adr/0032-un-codebase-puede-ser-personal.md)); se prende, se apaga y se lista por su nombre.

Una org o repo de sistema nuevo se agrega a mano en `user-submodules.json`, o con `/awi:org nueva|importar`.
