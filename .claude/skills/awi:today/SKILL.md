---
name: awi:today
description: Daily hub — detects the state of the day and opens the right ritual: check-in, plan, or close-out. Re-runnable throughout the day.
allowed-tools: Read, Write, Edit, Bash, Glob
model: sonnet
---

# /awi:today — Daily hub

Detects where the day stands and opens the skill that corresponds. Each ritual can also be called directly.

**Primero:** resolvé [el contexto del día](../shared/references/today-context.md): rutas, contexto compartido y working date.

## Detect state and route

Read `<agenda-base>daily/<working-date>.md` if it exists. Extract from frontmatter:
- `checked-in:` — true/false
- `checked-out:` — true/false

**Always check yesterday:** regardless of current hour, if yesterday's file exists and is not checked out, ask:

```
question: "Yesterday's <DayName> session is still open. What do you want to do?"
header: "Open session"
options:
  - label: "Continue yesterday"
    description: "Keep working on yesterday's plan"
  - label: "Close yesterday, start today"
    description: "Close yesterday, then check in for today"
```

- `"Continue yesterday"` → working date = yesterday, proceed to state detection below
- `"Close yesterday, start today"` → invoke `/awi:today-end <yesterday>` (full Q&A), then `/awi:today-start <today>`

**Otherwise** (no open yesterday session), determine state from the working date's file:
- **Not started** — file missing OR `checked-in: false` → invoke `/awi:today-start <working-date>`
- **In progress** — `checked-in: true`, `checked-out: false` → ask:
  ```
  question: "What do you need?"
  header: "Today"
  options:
    - label: "Check — view / refresh plan"    ← recommended
      description: "Build or refresh today's task list"
    - label: "End my day"
      description: "Day retrospective — planned vs actual, tomorrow handoff"
  ```
  Then invoke `/awi:today-plan <working-date>` or `/awi:today-end <working-date>`.
- **Done** — `checked-out: true` → invoke `/awi:today-end <working-date>` with note: "Day already closed — running retrospective anyway."
