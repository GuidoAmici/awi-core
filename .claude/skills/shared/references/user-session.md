# Sesión de usuario

Los procedimientos de `/awi:user` (`entrar`, `crear`, `cambiar`, `salir`). Cada subcomando dice cuál corre y cuándo.

## Authenticate and materialise

1. Verify GitHub auth:
   ```bash
   gh auth status
   ```
   If not authenticated, prompt: "Run `! gh auth login` in the terminal to authenticate, then re-run this command."

2. Get user info:
   ```bash
   gh api user --jq '{id: .id, login: .login, name: .name}'
   ```

3. If `_data/users/<id>/` already initialized — just update `current-user.json`. Skip steps 4–5.

4. Check for `my-awi-user` repo:
   ```bash
   gh repo view <login>/my-awi-user --json name 2>/dev/null && echo "exists" || echo "missing"
   ```

5. **If repo exists:**
   ```bash
   git clone -b only https://github.com/<login>/my-awi-user.git _data/users/<id>
   ```

   **If repo does not exist:**
   ```bash
   gh repo create <login>/my-awi-user --private --description "AWI user data"
   git clone -b only https://github.com/<login>/my-awi-user.git _data/users/<id>
   ```
   Then create initial `_data/users/<id>/awi-user-profile.md`:
   ```markdown
   ---
   github-id: <id>
   login: <login>
   name: <name>
   ---

   # <Full Name>

   ## Preferences

   ## Long-term patterns
   ```
   Commit and push this file inside the user's own repo:
   ```bash
   cd _data/users/<id> && git add -A && git commit -m "init: awi-user-profile" && git push origin only && cd -
   ```

6. Write `_data/users/current-user.json` (format below).

## Sync

Push current user's uncommitted data to GitHub before any user switch or logout:

```bash
cd _data/users/<github-id>
git add -A
git diff --cached --quiet || git commit -m "awi-user: sync"
git push origin only
cd -
```

If push fails, never proceed silently:

- **`cambiar` or `entrar` with another account** — warn the operator (name the unpushed commits and files) and continue: the clone stays on disk, so nothing is lost.
- **`salir`** — warn and ask whether to proceed. **Deactivate** deletes the clone, so proceeding destroys whatever did not reach GitHub.

## Deactivate

**Only `salir` runs this.** `cambiar` and `entrar` with another account never do: the previous user's clone stays on disk.

Makes the user's local data inaccessible without deleting the GitHub repo. Remove the local clone; the GitHub repo is untouched, so logging back in re-materialises it:

```bash
rm -rf _data/users/<github-id>
```

## Regenerate config

Regenerates instance-level derived configs by reading the incoming user's `user-config.json` and the active org config files. Run this after activating a new user (switch) and before deactivating the current user (logout).

```bash
python3 .claude/skills/awi:init/scripts/init_orgs.py
```

This materialises what the new user's `user-submodules.json` declares, without prompting or writing to `user-config.json`. See `/awi:init` for the full flow and exit codes.

## current-user.json

```json
{
  "user": "_data/users/<github-id>/",
  "github-id": "<github-id>",
  "login": "<login>",
  "since": "<YYYY-MM-DD>"
}
```

The `user` field is the `<user-root>` used by all other skills to resolve `<agenda-base>`. Read the date with `bash .claude/hooks/get-datetime.sh full`.
