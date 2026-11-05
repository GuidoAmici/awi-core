---
name: awi:user-switch
description: Switches to another user already materialised on this machine — syncs and deactivates the current one, then activates the new one. Usage: /awi:user-switch
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi:user-switch — Switch user

The procedures named below live in [Sesión de usuario](../shared/references/user-session.md).

1. Find the other users already materialised — the directories under `_data/users/` that hold a cloned repo and are not the current user:
   ```bash
   for d in _data/users/*/; do
     [ -d "$d/.git" ] && basename "$d"
   done
   ```
   Filter out the current `<github-id>` and present the available logins. If none found: "No other users registered. Use `/awi:user-login`."

2. If a current user exists, run **Sync** and **Deactivate** for them.

3. Activate the selected user, materialising their repo if it is not already there:
   ```bash
   [ -d _data/users/<new-id>/.git ] \
     || git clone https://github.com/<new-login>/my-awi-user.git _data/users/<new-id>
   ```

4. Update `_data/users/current-user.json`. Load and display the session primer from `_data/users/<new-id>/awi-user-profile.md`.

5. Run **Regenerate config**.

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:user-switch <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
