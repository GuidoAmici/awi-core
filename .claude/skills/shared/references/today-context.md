# Contexto del día

Lo que `/awi:today`, `/awi:today-start`, `/awi:today-plan` y `/awi:today-end` resuelven antes de tocar la agenda. Terminá las tres secciones antes de seguir con la skill.

## Path Resolution

Before accessing any agenda files:

1. Read `_data/users/current-user.json`
2. Extract the `user:` field — this is `<user-root>` (e.g. `_data/users/42481462/`)
3. `<agenda-base>` = `<user-root>agenda/`
4. Read `<user-root>user-submodules.json`. For each entry where `type: "org-workspace"` and `active: true`, build an entry in `<org-agenda-bases>`:
   - `org-name` → `_data/organizations/<org-name>/agenda/`
   - If the file doesn't exist, `<org-agenda-bases>` = empty list (no orgs active).

If `current-user.json` does not exist: stop and tell the operator to run `/awi:user-login`.

---

## Step 0 — Traer el contexto compartido

Corré esto **antes de leer cualquier archivo de agenda o issue**, sin preguntar:

```bash
python3 .claude/skills/shared/scripts/context_sync.py pull
```

El día se planifica sobre lo que hicieron los demás, no sobre la copia local de ayer. Si algún repo reporta `conflicto`, mostralo y seguí con el resto — la política completa está en [`docs/agents/contexto-compartido.md`](../../../../docs/agents/contexto-compartido.md).

No imprimas la salida cruda si todos los repos volvieron `al-día`: una línea alcanza (`Contexto al día.`). Si alguno trajo cambios, decí cuáles.

---

## Step 1 — Resolve working date

```bash
bash .claude/hooks/get-datetime.sh full
```

Read `<user-root>user-config.json`. Extract `day_start_hour` (default: `"00:00:00"` if absent). This is the **day boundary time** — the time at which a new working day begins (format `HH:MM:SS`).

**The day starts at `<day_start_hour>`.** The working date is the calendar date whose `<day_start_hour>` most recently passed:
- If current time ≥ `<day_start_hour>` → working date = today
- If current time < `<day_start_hour>` → working date = yesterday

**All file paths, dates, week numbers, and git log anchors use the working date throughout every mode.**

The working week follows from the working date (week starts Monday at `<day_start_hour>`).
Git log anchor: `--since="<working-date> <day_start_hour>"`

**Si la skill recibió una fecha como argumento, esa es la working date:** la eligió `/awi:today`, así que no la recalcules. `day_start_hour` se lee igual.
