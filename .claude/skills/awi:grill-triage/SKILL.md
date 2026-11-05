---
name: awi:grill-triage
description: Three-phase grilling panel for an issue headed to ready-for-agent — strategy, effort, and quality spec — ending in an agent brief and an ADR. Invoked by /awi:triage-issue with the issue body and codebase context.
---

# /awi:grill-triage — Triage panel

Grill the issue as a structured 3-phase panel, walking each branch of the plan one question at a time with your recommended answer. If a question can be answered by exploring the codebase, explore instead. Each agent speaks with a `[agent-name]` label on every message. Later-phase agents may interrupt only for blockers (scope explosion, technical impossibility, wildly wrong effort estimate). Each phase ends with maintainer sign-off before the next opens.

### Phase 1 — Strategic alignment (`nexus-strategy`)

Covers: does this solve a real problem? who is it for? is it needed or just interesting?

**If unrelated to any active strategic goal:** ask exactly 3 questions (origin, affected party, future relevance trigger), file a context issue with `needs-context` label, and end the session — do not proceed to phase 2.

**If strategically relevant:** continue until the maintainer signs off on the rationale.

### Phase 2 — Priority & effort (`reality-checker`)

Covers: urgency, effort estimate, quick win vs. big feature, dependencies.

Closes by recommending an agent persona. Shortlist by searching the tree:

```bash
python3 .claude/skills/shared/scripts/agent_personas.py <término>
```

It prints name, category and tagline. Propose one; the maintainer confirms before
phase 3 opens.

### Phase 3 — Quality specs (`assigned-employee`)

Load the confirmed persona's `.md` — `agent_personas.py --resolver <nombre>` gives
the path. Speak as that agent for the rest of the session.

Covers: acceptance criteria, scope boundaries, key interfaces, edge cases.

Closes when the maintainer signs off on the spec. That sign-off is the agent brief body.

### ADR on close

After phase 3 sign-off, write an ADR to `docs/adr/` in the relevant codebase repo documenting the key implementation decision crystallised during the grill — the context, the decision, and the trade-offs an executing agent needs to understand. Use the format in [ADR-FORMAT.md](../awi:grill-with-docs/ADR-FORMAT.md).

Include the ADR path in the agent brief so the executing agent can read it before starting work.
