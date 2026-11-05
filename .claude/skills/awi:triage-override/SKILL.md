---
name: awi:triage-override
description: Moves an issue to a triage role directly, on the maintainer's word, without evaluating it. Usage: /awi:triage-override <#N> <role>
---

# /awi:triage-override — Force a role

**Primero:** leé [los roles de triage](../shared/references/triage-roles.md), traé el contexto compartido como dicen ahí y aplicá su disclaimer a todo lo que publiques.

Read the issue's current labels and apply the role. Flag a transition that looks unusual and ask before proceeding.

`ready-for-agent` requires a completed grill session. If the issue has none, warn: "This issue hasn't been grilled. `/awi:delegate-issue` will skip it. Do you want to run a grill session now?" If they confirm skip, apply the label and add a comment noting the grill was bypassed.
