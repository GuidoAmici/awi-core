---
name: awi:break-start
description: Starts a break — logs the time and motive in today's daily file and publishes the shared context. Usage: /awi:break-start <motive>
---

# /awi:break-start — Start a break

Logs the start of a break, so `/awi:wrap-session` can calculate actual work time.

## Path Resolution

Before accessing any agenda files:

1. Read `_data/users/current-user.json`
2. Extract the `user` field — this is `<user-root>` (e.g. `_data/users/42481462/`)
3. `<agenda-base>` = `<user-root>agenda/`

If `current-user.json` does not exist: stop and tell the operator to run `/awi:user-login`.

Get the current time:
```bash
bash .claude/hooks/get-datetime.sh time
```

Read `<agenda-base>daily/YYYY-MM-DD.md`. If the file doesn't exist, say:

> No daily file for today. Run `/awi:today-start` first.

## Log the break

Append to the `## Breaks` section:

```markdown
- **HH:MM** — [motive] — started
```

## Publish the shared context

Un descanso es el corte lógico más barato que hay: el trabajo ya está hecho y nadie lo está tocando.

```bash
python3 .claude/skills/shared/scripts/context_sync.py status
python3 .claude/skills/shared/scripts/context_sync.py push --repo <nombre> --message "<mensaje>"
```

Un `push` por repo con cambios, **sin pedir confirmación**, con un mensaje que vos redactás describiendo lo que cambió de verdad ([Conventional Commits](../../../_system/_agentic-workflow-integrator/references/commit-format.md)). Si `status` no reporta nada, no corras `push`.

Los codebases que `status` liste en su sección aparte **no se publican acá**: el código avanza en su propia sesión, supervisado. Nombralos si hay algo pendiente, y nada más.

Contale al operador qué se publicó, una línea por repo:

> Break started at HH:MM. Say `/awi:break-end` when you're back.
>
> Publicado: `newhaze` — docs(newhaze): auditoría de identidad visual de Mark

Si algún repo vuelve `conflicto` o `sensible`, decilo acá: es el mejor momento para enterarse, no al cerrar la sesión. No lo resuelvas por tu cuenta.

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:break-start <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
