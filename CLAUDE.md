# AWI — Agentic Workflow Integrator

AWI es el gestor de contexto empresarial del operador: ordena en un filetree la agenda, la documentación y las decisiones de cada organización, y las deja al alcance de la sesión donde se toma la decisión. Este archivo es la fuente de verdad de sus reglas y se carga en cada sesión, así que trae sólo lo que se usa siempre: lo situacional vive en el doc que nombra la tabla del final ([ADR 0029](docs/adr/0029-lo-que-se-carga-siempre-es-lo-que-se-usa-siempre.md)).

La forma de la respuesta no vive acá: la trae el plugin [`answerable`](plugins/answerable/rules/answerable.md), que la inyecta al abrir la sesión.

## Siempre

- **La fecha se pregunta, no se supone:** `bash .claude/hooks/get-datetime.sh full`.
- **Medí el artefacto antes de citar lo que se escribió sobre él.** El `.blend`, la base, el repo son la verdad; un handoff o un output son afirmaciones sobre ella, y envejecen solas. Antes de medir, fijate si tenés el original o una copia (una exportación, un `.xlsx` bajado). Si es copia y el original no se puede leer, la fecha de la copia va en la primera línea del resultado.
- **Los comandos que ejecutás vos llevan rutas relativas** desde la raíz del proyecto. Una ruta absoluta puede pedir un permiso que la relativa ya tiene.
- **Commiteá en los cortes lógicos de la tarea**, en [Conventional Commits con scope](_system/_agentic-workflow-integrator/references/commit-format.md) — `docs(newhaze): …`, `chore(sync): …`. No hay hook de auto-commit para el trabajo: no dejes trabajo terminado sin commitear, ni commitees después de cada `Write`.
- **Antes de pasarle una acción al operador, fijate si la podés hacer vos.** Si no la frena una gate (un hash, un OK pedido, una guarda), la hacés: variables de entorno, redeploys, permisos, cargas. Si lo que te frena es el acceso, pedí el acceso como primera opción y ofrecé, como alternativa, que la haga él con tu guía paso a paso.
- **`<user-root>` es el del perfil AWI de esta sesión,** no el de `current-user.json`: la sesión queda asociada al perfil activo cuando arrancó, aunque otra sesión cambie de usuario después ([ADR 0031](docs/adr/0031-la-sesion-conserva-su-perfil.md)). Lo da `python3 .claude/skills/shared/scripts/sesion_perfil.py raiz`. De ahí salen todas las rutas de agenda; `<agenda-base>` es `<user-root>agenda/`.
- **Las rutas de directorio se declaran en un solo lugar,** `.claude/skills/shared/scripts/paths.py`. Un script las importa de ahí; un `SKILL.md` nombra la constante (`ORGANIZATIONS_RELDIR`) en vez de escribir la ruta.

## Tocar código es pedir un worktree

Dos sesiones sobre el mismo checkout se pisan **en silencio**: un working tree tiene un solo `HEAD`. Antes de la primera rama o el primer commit en un codebase:

```bash
python3 .claude/skills/shared/scripts/worktree.py provision <codebase> <tu-rama>
```

`worktree-guard.py` bloquea el `git checkout` que se saltee esto. Qué aísla y qué no: [`worktrees-paralelos.md`](docs/agents/worktrees-paralelos.md).

## Lo que levantás lo manejás vos

- **Docker caído no es un pedido para el operador:** `bash .claude/hooks/docker-up.sh`. Sólo sale con 1 cuando hace falta el operador de verdad, y ahí le decís qué falló ([`docker-wsl.md`](docs/agents/docker-wsl.md)).
- **El Supabase local que levantás lo bajás antes de cerrar la tarea:** `supabase stop --workdir <codebase-o-worktree>`, nunca con `--no-backup`. Cada stack son ~1,7 GiB dentro de la VM de WSL ([`worktrees-paralelos.md`](docs/agents/worktrees-paralelos.md#que-no-se-acumulen)).

## Contexto compartido

Traer y publicar los repos de contexto (agendas y documentación, nunca codebases) **no se pregunta**: lo hacen las skills que abren cada momento y tres hooks de `context_autosync.py`. Cuando un hook te pide registrar la sección «Para registrar (wrap)», lo hacés antes de seguir. Los estados `conflicto`, `sensible` y `otra-rama` los decide el operador: [`contexto-compartido.md`](docs/agents/contexto-compartido.md).

## Estructura

Cada `_data/organizations/<name>/` y cada `_data/users/<github-id>/` es **un repo de git aparte**, declarado en `user-submodules.json` y materializado por `git clone`; nada es un submódulo ([ADR 0009](docs/adr/0009-manifiestos-json-en-lugar-de-submodulos.md)). `_data/` está en `.gitignore` por corrección: sin eso un `git add -A` en la raíz se traga los hijos como repos embebidos.

## Dónde está cada regla

| Cuándo | Dónde |
|---|---|
| Leer o escribir un issue, sus labels, cerrar el loop | [issue-tracker.md](docs/agents/issue-tracker.md), [triage-labels.md](docs/agents/triage-labels.md) |
| Usar el vocabulario de una org (`CONTEXT-MAP.md`) | [domain.md](docs/agents/domain.md) |
| Despachar un subagente (el brief trae el stack, la persona el rol) | [delegacion.md](docs/agents/delegacion.md) |
| Registrar una decisión o un ADR (`status:`, `affects:`) | [decisiones.md](docs/agents/decisiones.md) |
| Hacer un artifact (Design System de la org, fuente en el repo) | [artifacts.md](docs/agents/artifacts.md) |
| Un PR trae migraciones | [migraciones-en-pr.md](docs/agents/migraciones-en-pr.md) |
| Pentesting con Strix | [strix-pentesting.md](docs/agents/strix-pentesting.md) |
| C: se queda sin espacio (discos de WSL) | [discos-wsl.md](docs/agents/discos-wsl.md) |
| Definir un término del dominio | [definitions.md](_system/_agentic-workflow-integrator/definitions.md) y [CONTEXT.md](CONTEXT.md) |
| Escribir un archivo de agenda | [file-formats.md](_system/chief-of-staff/references/examples/file-formats.md) |
| Decidir si algo va a `people/` o a `user-profile-inference/` | [routing-rules.md](_system/_agentic-workflow-integrator/routing-rules.md) |
| Clasificar con confianza dudosa | [confidence-scoring.md](_system/_agentic-workflow-integrator/confidence-scoring.md) |
| Escribir `.abstract.md` / `.overview.md` | [navigation-patterns.md](_system/_agentic-workflow-integrator/navigation-patterns.md) |
| Auditar qué pasó con git | [git-audit-commands.md](_system/_agentic-workflow-integrator/references/git-audit-commands.md) |
| Escribir copy para un consumidor | [tldr.md](_system/_agentic-workflow-integrator/references/tldr.md) |
| Buscar el comando de una skill | [tables/skills.md](_system/_agentic-workflow-integrator/tables/skills.md) |

## Cierre de sesión

Corré `/awi:wrap-session`: cierra los hilos, guarda las observaciones sobre el operador, publica el contexto y reporta.
