---
name: awi:today-start
description: Morning check-in — energy, working hours, blocks, orgs, and today's commitments. Use to start the day, before building the plan. Usage: /awi:today-start [YYYY-MM-DD]
allowed-tools: Read, Write, Edit, Bash, Glob
model: sonnet
---

# /awi:today-start — Morning check-in

**Primero:** resolvé [el contexto del día](../shared/references/today-context.md): rutas, contexto compartido y working date.

**Do NOT skip questions.** The daily plan is only valid after the check-in is written.

### A0 — Enforcement gates

#### Monday gate: Mental model

If today is **Monday**:

1. Read this week's weekly file: `<agenda-base>weekly/YYYY-WNN.md`
2. Find `## Mental Model of the Week`
3. If present:

> 📖 This week's mental model: [[mental-models/<slug>]] — [reason]. Take 5 minutes to read it before diving in.

4. If missing, note it and continue.

### A1 — Check-in questions (Q1–Q3)

Ask the following **one at a time** using AskUserQuestion:

**Q1 — Energy:**
```
question: "How's your energy today?"
header: "Energy"
options:
  - label: "High"
    description: "Sharp — ready for deep, focused work"
  - label: "Medium"
    description: "Functional — can execute but not peak"
  - label: "Low"
    description: "Maintenance mode — easy tasks only"
```

**Q2 — Working hours:**
```
question: "When are you starting and finishing today?"
header: "Hours"
options:
  - label: "Now → noon"
  - label: "Now → 3pm"
  - label: "Now → 6pm"
  - label: "Other — I'll type the exact times"
```
If "Other", output: "What time are you starting and finishing? (e.g. 10:00 → 14:30)" and wait for free-text reply. Parse HH:MM from the answer.

**Q3 — Scheduled blocks:**
```
question: "Any fixed blocks today that eat into work time?"
header: "Blocks"
options:
  - label: "No blocks — full window available"
  - label: "Yes — I have blocks"
```
If "Yes", output: "Describe each block and its duration (e.g. 'gym — 1h, lunch — 30m')." and wait for free-text reply.

| energy answer | Energy ceiling |
|---|---|
| High | high |
| Medium | medium |
| Low | low |

**Q4 — Working orgs:**

Read `<user-root>user-submodules.json` and list every entry where `type: "org-workspace"` and `active: true`. Ask with `multiSelect: true`, one option per active org:
```
question: "Which orgs are you working today?"
header: "Orgs"
multiSelect: true
options:
  - label: "<org-name>"
    description: "Issues from <org-name>'s tracker"
  - (one per active org)
```
The answer is `<working-orgs>` — the list of org names selected. If every active org is selected, still record them explicitly.

**Q5 — Personal issues:**
```
question: "Include your personal issues today?"
header: "Personal"
options:
  - label: "Yes — include them"
    description: "Issues from your own repo alongside org work"
  - label: "No — org work only"
    description: "Keep the day scoped to the orgs you picked"
```
The answer is `<include-personal>` (true/false).

### A1.5 — Q6: What are you committing to finishing today?

Run, passing the Q4/Q5 answers — the check-in has not written them to the daily file yet, so the flags are how the script learns them:
```bash
python3 .claude/skills/shared/scripts/today_issues.py --working-date <working-date> \
  --org <org1> --org <org2> \
  --personal          # or --no-personal, per Q5
```

Parse the JSON. Display the top `priority:high` issues (up to 10) as a numbered list grouped by org, with title and body summary. Example:

```
**newhaze**
  1. newhaze-webapp#30 — publicar la política de privacidad, que bloquea la verificación de OAuth
  2. newhaze-webapp#22 — completar la pantalla de consentimiento de Google para salir de modo testing

**rabbitek**
  3. rabbitek-org#14 — rehacer el picker diario del Q4 como TUI curses

Which issues are you committing to today? Type up to 3 numbers (e.g. "1, 3"). Press Enter with no input to skip.
```

Wait for user reply. Parse issue numbers from their response (hard cap: 3). If no input, proceed with no anchored tasks.

These become **anchored tasks** in `/awi:today-plan` — scheduled first.

### A2 — Calculate time budget

Compute from Q2 answers:

```
Start time:        [HH:MM from Q2]
End time:          [HH:MM from Q2]
Working window:    end - start
Scheduled blocks:  [sum from Q3]
Available time:    working window - scheduled blocks
```

Show:

> Your day: start [HH:MM], stop [HH:MM], [Xh Ym] available after scheduled blocks.

### A3 — Write to daily file

Create or update `<agenda-base>daily/YYYY-MM-DD.md`. Preserve all existing sections.

```markdown
---
type: daily
date: YYYY-MM-DD
checked-in: true
checked-out: false
energy-ceiling: high | medium | low
start-time: "HH:MM"
end-time: "HH:MM"
working-orgs: [org1, org2]
include-personal: true | false
---

# DayOfWeek, Month DD

## Morning Check-in
- **Feeling:** [answer] → energy ceiling: [high/medium/low]
- **Working:** [HH:MM] → [HH:MM]
- **Scheduled blocks:**
  - [block description] — [duration]
  - (or "None")
- **Orgs:** [org1, org2] · personal issues: [yes/no]
- **Committing to:**
  - [issue ref or description]

## Time Budget
| | |
|---|---|
| Start | HH:MM |
| End | HH:MM |
| Working window | Xh Ym |
| Scheduled blocks | Xh Ym |
| Available for tasks | Xh Ym |
```

After writing:

> Check-in saved. Run `/awi:today-plan` to build your plan.

Log: `python3 .claude/skills/shared/scripts/log_command.py awi:today-start completed`
