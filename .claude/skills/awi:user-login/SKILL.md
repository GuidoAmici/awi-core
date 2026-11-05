---
name: awi:user-login
description: Logs this machine in with the GitHub account — materialises my-awi-user and loads the profile for the session. Usage: /awi:user-login
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi:user-login — Log in

To change between users already on this machine, use `/awi:user-switch`.

1. Run [Authenticate and materialise](../shared/references/user-session.md#authenticate-and-materialise).
2. Display the session primer from `_data/users/<id>/awi-user-profile.md`: role, active preferences, and long-term patterns, in 3–5 bullets.

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:user-login <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
