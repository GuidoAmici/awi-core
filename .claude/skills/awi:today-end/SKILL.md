---
name: awi:today-end
description: Day retrospective — planned vs actual, energy, week pulse, and tomorrow's handoff; closes the day. Use at the end of the day. Usage: /awi:today-end [YYYY-MM-DD]
allowed-tools: Read, Write, Edit, Bash, Glob
model: sonnet
---

# /awi:today-end — Close the day

**Primero:** resolvé [el contexto del día](../shared/references/today-context.md): rutas, contexto compartido y working date.

### C0 — Which day?

Use the working date as `<target-date>` for all file reads and writes in this skill.

### C1 — Get the full picture

Read `<agenda-base>daily/<target-date>.md`. Extract:
- `energy-ceiling` from frontmatter
- Morning commitments from `## Morning Check-in`
- Time budget from `## Time Budget`
- All `## Session Log` sections
- All `## Breaks` entries

Read current week file. Derive the ISO week number from the **working date** (not wall-clock):

```bash
date -d "<working-date>" '+%G-W%V'
```

Read `<agenda-base>weekly/YYYY-WNN.md`. If it doesn't exist, create with minimal structure before continuing:

```markdown
---
type: weekly
week: YYYY-WNN
status: no-review
---

# Week NN — Month D–D, YYYY

> No `/awi:week-review` was run this week. File created retroactively by `/awi:today` on YYYY-MM-DD.

## Selected for This Week

*(No tasks formally selected — week-review not run.)*

## Week Pulse
```

Populate `## Week Pulse` from daily session logs.

### C2 — Ask two questions (one at a time)

**Q1:** How did today feel? Energy held up, dropped, or never arrived? Any frustration, momentum, or surprise?

**Q2:** What went as planned today? What didn't — and why?

### C3 — Build the retrospective

#### Planned vs actual
- `[x]` committed and done
- `[ ]` committed and skipped (include why if known)
- `[+]` unplanned but done

#### Deviation analysis
If reactive work dominated or committed tasks were skipped — name it plainly. No moralizing.

#### Energy read
Cross-reference answer with actual. Did breaks correlate with energy drops? Did gating hold?

#### Week pulse
> **Week so far:** [N of M selected tasks done] — [on track / behind / ahead]. [One sentence on risk or momentum.]

#### Tomorrow handoff
> **Tomorrow, start with:**
> 1. [task] — because [reason]
> 2. [task] — because [reason]

### C4 — Write to daily file

Append `## Day Review` to `<agenda-base>daily/<target-date>.md`. Update `checked-out: false` → `checked-out: true` in frontmatter.

```markdown
## Day Review

### Planned vs Actual
- [x] [commitment] — done
- [ ] [commitment] — skipped ([reason if known])
- [+] [unplanned work] — reactive

### Deviations
[One short paragraph.]

### Energy
[One sentence.]

### Week pulse
[N of M selected tasks done] — [on track / behind / ahead]. [One sentence.]

### Tomorrow
1. [task or thread]
2. [task or thread]
```

Tell the user the full retrospective out loud before writing.

### C5 — Write org daily files

For each org that had tasks in today's plan (same trigger as the org daily files of `/awi:today-plan`), update `<org-agenda-base>daily/<target-date>.md`:

- Set `## Work Log` → `Completed:` based on `[x]` items from user daily
- Append `## Session Summary`:

```markdown
## Session Summary
### Planned vs Actual
- [x] [org task] — done
- [ ] [org task] — skipped ([reason if known])

### Notes
[One sentence — what moved, what didn't, handoff if relevant.]
```

Create `<org-agenda-base>daily/` directory if it doesn't exist.

### C6 — Friday gate: Week review

If `<target-date>` is a **Friday**:

1. Check if this week's weekly file exists: `<agenda-base>weekly/YYYY-WNN.md`
2. If it doesn't exist, or has no `## Selected for This Week` section with actual content:

> ⚠ Week review not done. Run `/awi:week-review` before closing Friday — it sets next week's priorities.

**Block the close-out.** Do not write `checked-out: true` or log `today-end` until `/awi:week-review` is complete.

Once `/awi:week-review` is done, return here and finish this skill normally.

Log: `python3 .claude/skills/shared/scripts/log_command.py awi:today-end completed`
