---
name: awi:triage-list
description: Shows which issues need triage attention, or which are in a given role such as ready-for-agent. Usage: /awi:triage-list [role]
---

# /awi:triage-list — What needs attention

**Primero:** leé [los roles de triage](../shared/references/triage-roles.md) y traé el contexto compartido como dicen ahí.

If a role was given (e.g. `ready-for-agent`), query the issues in that role.

Otherwise, query the issue tracker and present three buckets, oldest first:

1. **Unlabeled** — never triaged.
2. **`needs-triage`** — evaluation in progress.
3. **`needs-info` with reporter activity since the last triage notes** — needs re-evaluation.

Show counts and a one-line summary per issue. Let the maintainer pick, and continue with `/awi:triage-issue <#N>`.
