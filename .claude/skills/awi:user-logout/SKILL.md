---
name: awi:user-logout
description: Logs out the current user — syncs their data, regenerates the derived config, and removes the local clone. The GitHub repo stays. Usage: /awi:user-logout
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi:user-logout — Log out

The procedures named below live in [Sesión de usuario](../shared/references/user-session.md).

1. Read `_data/users/current-user.json`. If it does not exist, say "No user logged in." and stop.
2. Run **Sync** for the current user.
3. Run **Regenerate config**.
4. Run **Deactivate** for the current user.
5. Delete `_data/users/current-user.json`.
6. Output:
   ```
   Logged out @<login>. Run /awi:user-login to log in again.
   ```

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:user-logout <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
