---
status: Accepted
---

# Un codebase puede ser personal

> **Estado: aceptado (2026-12-19).** Lo pidió el operador: asociar un repo de código propio «como codebase en mi usuario de AWI».

**Qué quiero:** declarar un repo de código mío, sin organización, en mi `user-submodules.json`.
**Qué querés que haga:** agregar la entrada `"type": "codebase"` y correr `/awi:init`.
**Qué obtiene:** AWI lo clona, lo lista con `/awi:repo` y lo aísla en worktrees como a un codebase de una org.
**Por qué vale la pena:** un repo suelto quedaba con `parent="AWI"`, `is_codebase` daba falso y `context_sync.py` lo publicaba solo, como si fuera contexto.

## Decisión

1. **Entrada de primer nivel con `"type": "codebase"`** (`url`, `path`, `branch`, `active`). El `path` cuelga del repo del usuario: `_data/users/<github-id>/codebase/<nombre>`.
2. **Se resuelve como codebase:** `manifest.plan()` devuelve un `Repo` con `personal=True`, `parent` = github-id e `is_codebase` verdadero. Queda fuera del autosync de contexto ([ADR 0020](0020-el-ciclo-de-contexto-se-ancla-en-las-skills.md)), `/awi:init` lo clona en la pasada de codebases, `toggle_repo.py` lo prende y apaga, `worktree.py` lo encuentra por `<nombre>` o `<github-id>/<nombre>`, y `gh-auth-pre.py` no lo commitea al cambiar de cuenta.
3. **El repo del usuario no puede tragárselo.** Al clonar, `/awi:init` agrega `/codebase/<nombre>/` a `.git/info/exclude` del repo del usuario (idempotente). Se eligió `info/exclude` y no `.gitignore` porque es local a la máquina, no agrega cambios versionados al repo del operador y no necesita commit.
4. **Aditivo:** un manifiesto sin entradas `codebase` resuelve exactamente igual que antes.
