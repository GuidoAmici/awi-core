---
name: awi:user-prefs
description: Shows who is logged in and their preferences and long-term patterns, and edits them on request. Usage: /awi:user-prefs
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi:user-prefs — User preferences

1. Read `_data/users/current-user.json`. If it does not exist, say "No user logged in. Run `/awi:user-login`." and stop.
2. Show the status line:
   ```
   Logged in as: <name> (@<login>) — _data/users/<github-id>/
   ```
3. Read `_data/users/<github-id>/awi-user-profile.md`. Display the Preferences and Long-term patterns sections.
4. Ask if the operator wants to edit anything. If yes, use Write to update the file and run [Sync](../shared/references/user-session.md#sync).

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:user-prefs <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
