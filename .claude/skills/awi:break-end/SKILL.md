---
name: awi:break-end
description: Ends the open break — pulls the shared context, logs the duration, and shows the day's break and work-time totals. Usage: /awi:break-end
---

# /awi:break-end — End a break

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

## Bring the shared context

Traé lo que haya pasado mientras no estabas, sin preguntar:

```bash
python3 .claude/skills/shared/scripts/context_sync.py pull
```

## Close the break

Find the last `started` entry in `## Breaks` that has no end time. Calculate duration.

Update the line:

```markdown
- **HH:MM – HH:MM** — [motive] — Xm
```

## Show the totals

Read the `## Time Budget` section to calculate remaining work time = available - breaks taken.

```
Break:              Xm ([motive])
Total breaks today: Xh Ym
Remaining work time: Xh Ym
```

Si el `pull` trajo cambios de otra persona, nombralos en una línea antes de los totales. Si no, no lo menciones.

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:break-end <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
