---
name: awi:triage-issue
description: Triages one issue through the triage roles — gathers context, recommends, reproduces bugs, grills, and applies the outcome. Use to evaluate a bug or feature request, or to prepare it for an AFK agent. Usage: /awi:triage-issue <#N>
---

# /awi:triage-issue — Triage one issue

**Primero:** leé [los roles de triage](../shared/references/triage-roles.md), traé el contexto compartido como dicen ahí y aplicá su disclaimer a todo lo que publiques.

## Reference docs

- [AGENT-BRIEF.md](AGENT-BRIEF.md) — how to write durable agent briefs
- [OUT-OF-SCOPE.md](OUT-OF-SCOPE.md) — how the `.out-of-scope/` knowledge base works

## Steps

1. **Gather context.** Read the full issue (body, comments, labels, reporter, dates). Parse any prior triage notes so you don't re-ask resolved questions. Explore the codebase using the project's domain glossary, respecting ADRs in the area. Read `.out-of-scope/*.md` and surface any prior rejection that resembles this issue.

2. **Recommend.** Tell the maintainer your category and state recommendation with reasoning, plus a brief codebase summary relevant to the issue. Wait for direction.

3. **Reproduce (bugs only).** Before any grilling, attempt reproduction: read the reporter's steps, trace the relevant code, run tests or commands. Report what happened — successful repro with code path, failed repro, or insufficient detail (a strong `needs-info` signal). A confirmed repro makes a much stronger agent brief.

4. **Grill (mandatory for `ready-for-agent`).** Run `/awi:grill-triage`. Pass the full issue body and codebase context as the plan under review. The grill produces:
   - A completed 3-phase sign-off (strategic rationale → employee assignment → quality spec)
   - An ADR filed to `docs/adr/` in the relevant codebase repo

   Do not proceed to step 5 until both outputs exist.

5. **Apply the outcome:**
   - `ready-for-agent` — post an agent brief comment ([AGENT-BRIEF.md](AGENT-BRIEF.md)) including `**Assigned agent:**`, `**Model:**`, and `**ADR:**` (path to the ADR written during the grill). This label may only be applied after a completed grill session.
   - `ready-for-human` — same structure as an agent brief, but note why it can't be delegated (judgment calls, external access, design decisions, manual testing).
   - `needs-info` — post triage notes (template below).
   - `wontfix` (bug) — polite explanation, then close.
   - `wontfix` (enhancement) — write to `.out-of-scope/`, link to it from a comment, then close ([OUT-OF-SCOPE.md](OUT-OF-SCOPE.md)).
   - `needs-triage` — apply the role. Optional comment if there's partial progress.

## Needs-info template

```markdown
## Triage Notes

**What we've established so far:**

- point 1
- point 2

**What we still need from you (@reporter):**

- question 1
- question 2
```

Capture everything resolved during grilling under "established so far" so the work isn't lost. Questions must be specific and actionable, not "please provide more info".

## Resuming a previous session

If prior triage notes exist on the issue, read them, check whether the reporter has answered any outstanding questions, and present an updated picture before continuing. Don't re-ask resolved questions.
