---
name: awi:today-plan
description: Builds or refreshes today's task list from issues, energy, and available time. Requires a morning check-in; re-runnable throughout the day. Usage: /awi:today-plan [YYYY-MM-DD]
allowed-tools: Read, Write, Edit, Bash, Glob
model: sonnet
---

# /awi:today-plan — Today's plan

**Primero:** resolvé [el contexto del día](../shared/references/today-context.md): rutas, contexto compartido y working date.

If daily file has no `## Morning Check-in` section:

> No morning check-in found. Run `/awi:today-start` first.

And stop.

### B1 — Run the data script

```bash
python3 .claude/skills/shared/scripts/today_issues.py --working-date <working-date>
```

No org flags here — the script reads `working-orgs` and `include-personal` from the daily file's frontmatter, which the morning check-in already wrote.

Parse the JSON output. Surface any `errors` to the user before continuing.

The JSON now includes a `body` field on every issue — use it when building the plan and when reasoning about what each issue requires. Do not just use titles.

Read anchored tasks (commitments) from `## Morning Check-in` in the daily file.

### B2 — Gather active projects

Active projects are still read from files — they are context docs, not issues.

```bash
grep -rl "status: active" <org-agenda-base>projects/ 2>/dev/null
```

Read each matching file. Extract: project name, `## Next Action` content. Keep as project context, not as scheduled tasks. Run for each active org.

**Git log:**

```bash
git log --since="<working-date> <day_start_hour>" -E --grep='^(cos|feat|fix|docs|chore|refactor|perf|test|build|ci|style|revert)(\([^)]+\))?!?: ' --oneline
```

### B2.5 — Build convergence map

Group all gathered tasks (personal + org) into **2–5 themes** by domain/project cluster. Rules:

1. Name each theme concisely (e.g. "NewHaze DS v2", "CI/CD Infra", "AWI Tooling")
2. Count pending/in-progress items per theme
3. Identify **gate issues** — issues blocking multiple others (look for "blocked by" / "depends on" in issue body, or `priority:high` issues whose `project:` label appears in many other issues). Mark as gate.
4. Pick the top 1–2 recommended focus themes based on: gates unlocked, priority density, active momentum.

If more than 8 themes, merge the smallest into "Other".

This map is informational only — it does not change task ordering or time budget.

### B3 — Build the plan

**Ordering:**
1. Pinned issues first (manually flagged `pinned` label)
2. Anchored tasks (morning commitments) — match against issue titles if possible
3. `priority:high` open issues — sorted by energy tier
4. `priority:medium` open issues
5. `priority:low` — list only, don't schedule unless time permits
6. Active projects — next action only if time remains

**Energy gating:**
- Ceiling low → move all `energy:high` and `energy:medium` issues to `## Deferred (energy)`
- Ceiling medium → allow `energy:high` before midday only; rest deferred
- Ceiling high → no gating

**Time gating:**

Sum `duration` labels of scheduled issues. If total exceeds available time:

```
⚠ Overloaded: Planned Xh Ym | Available Xh Ym | Over by Xh Ym
```

Ask:

> This day is overloaded by [amount]. What should we defer?

Wait before writing.

**On re-run:**
- Recalculate remaining time (available minus completed issue durations)
- Keep `[x]` items in place
- Update `## Today So Far` with latest git log
- Include issues added since last run
- Show: `Remaining: Xh Ym of Xh Ym`

### B4 — Update daily file

Preserve: `## Morning Check-in`, `## Time Budget`, `## Session Log`, `## Breaks`.

Update or create:

```markdown
## Pinned
- [ ] [issue title] `[org-name]` — `energy:` `duration:` `priority:` — [org-workspace#N]

## Today's Plan
- [ ] [issue title] `[org-name]` — `energy:` `duration:` `priority:` — [org-workspace#N]
- [ ] [issue title] `[org-name]` — `energy:` `duration:` `priority:` — [org-workspace#N]

## Deferred (energy)
- [issue title] `[org-name]` — deferred: energy ceiling is [level] — [org-workspace#N]

## Active Projects
- [Project Name] `[org-name]` — next: [next action from project file]

## Convergence Map
> Cross-org snapshot — [N] pending items across [M] orgs + personal

| Theme | Tasks | Gate |
|-------|-------|------|
| [Theme name] | N | [gate task or —] |

**Focus:** [Theme X] → [reason: gate unlocked / priority / momentum]

## Today So Far
- [items from git log since last 6am]
```

After writing user daily, write org daily files:

For each org in `<org-agenda-bases>` that has at least one task appearing (checked `[x]` or unchecked `[ ]`) in the user's plan, create or update `<org-agenda-base>daily/YYYY-MM-DD.md`:

```markdown
---
type: org-daily
date: YYYY-MM-DD
org: <org-name>
---

# <Org Display Name> — DayOfWeek, Month DD

## Work Log
- **User:** <display name from current-user.json>
- **Tasks in scope:** [task name], [task name], ...
- **Completed:** [task name], ... (or "None")

## Session Log
- [items from git log since midnight filtered to this org's paths]
```

If `<org-agenda-base>daily/` does not exist, create it. Skip orgs with no tasks in today's plan.

Log: `python3 .claude/skills/shared/scripts/log_command.py awi:today-plan completed`
