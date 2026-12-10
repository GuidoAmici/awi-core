---
name: awi:org
description: Creates a new org or imports one from its GitHub repo.
argument-hint: "<nueva|importar> <nombre>"
---

# /awi:org — Organizaciones

Sin subcomando o sin nombre, preguntá. Nombre de ejemplo: `acme-corp`.

## nueva `<nombre>`

1. Armá el esqueleto: `python3 .claude/skills/awi:org/scripts/init_org.py <nombre>`. Crea `_data/organizations/<nombre>/` con `agenda/` (tasks, projects, people, ideas, daily, weekly, outputs, planning, user-profile-inference), `documentation/`, `codebase/`, `CLAUDE.md` y `.gitignore`, y hace `git init` con el commit inicial.
2. Preguntá si crea el repo en GitHub (`<login>` es el `login` de `_data/users/current-user.json`). Si sí:
   ```bash
   gh repo create <login>/<nombre> --private --description "<nombre> workspace"
   git -C _data/organizations/<nombre> remote add origin https://github.com/<login>/<nombre>.git
   git -C _data/organizations/<nombre> push -u origin main
   ```
   Si no, no se registra: el manifiesto necesita la URL del remoto.
3. Registrala en `user-submodules.json` con `url`, `path` y `branch` (`_data/` está en `.gitignore`: nada de ahí se versiona desde la raíz).

## importar `<nombre>`

1. Pedí la URL del repo de la org (`https://github.com/<login>/<nombre>`); si el nombre no sale de la URL, confirmá el nombre de la carpeta local.
2. `git clone <url> _data/organizations/<nombre>` y agregá la entrada a `user-submodules.json` (`url`, `path`, `branch`).
3. Completá lo que falte: `python3 .claude/skills/awi:org/scripts/import_client.py <nombre>` crea sólo lo ausente, nunca pisa, y commitea si agregó algo.

## Al terminar

```
<nombre> lista.
  _data/organizations/<nombre>/agenda/         tareas, proyectos, personas, daily, weekly, outputs
  _data/organizations/<nombre>/documentation/  contexto y temas
  _data/organizations/<nombre>/codebase/       cada codebase se clona acá
Siguiente: declará los codebases en el `codebases.json` de la org y corré `/awi:init`.
```
