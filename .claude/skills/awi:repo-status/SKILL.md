---
name: awi:repo-status
description: Lists every AWI repo — orgs, system repos, and codebases — and whether it is on or off for this operator. Usage: /awi:repo-status
---

# /awi:repo-status — Repo status

Reads the current operator's `user-submodules.json`, without changing anything. To turn something on or off, use `/awi:repo-toggle`.

```bash
python3 .claude/skills/awi:repo-toggle/scripts/toggle_submodule.py status
```

Show the script output directly.

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:repo-status completed
```
