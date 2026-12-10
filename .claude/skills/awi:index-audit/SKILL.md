---
name: awi:index-audit
description: Lists folders missing .abstract.md or .overview.md, read-only.
allowed-tools: Read, Bash, Glob
model: haiku
---

# /awi:index-audit — Context file audit

Run the discovery and the audit in [Archivos de contexto L0/L1](../shared/references/index-context-files.md). This skill only reads; to fix the gaps, run `/awi:index-fix`.

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:index-audit <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
