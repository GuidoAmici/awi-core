# Sesión de usuario

Los procedimientos de `/awi:user` (`entrar`, `crear`, `cambiar`, `salir`). Cada subcomando dice cuál corre y cuándo.

## Authenticate and materialise

1. Verify GitHub auth:
   ```bash
   gh auth status
   ```
   If the person logging in is already the active account, go to step 2. Otherwise —not authenticated, or the active account belongs to someone else— authenticate them **from the browser**. Never send them to a terminal: `gh auth login` is interactive and `! gh auth login` from the chat has no TTY to prompt on.

   Start the device flow in the background (`run_in_background: true`) with every option passed as a flag, so `gh` asks nothing:
   ```bash
   gh auth login --hostname github.com --git-protocol https --web < /dev/null > <scratchpad>/gh-login.log 2>&1
   ```
   Read the log for the one-time code, then give the operator:
   ```
   1. Abrí https://github.com/login/device
   2. Si GitHub muestra otra cuenta, cerrá esa sesión y entrá con la tuya.
   3. Pegá el código: <XXXX-XXXX>
   4. Apretá "Authorize GitHub CLI".
   El código vence en ~15 minutos.
   ```
   Wait for the background task to finish — it exits when they authorize. `gh` keeps every account it was given and makes the new one active; to return to a previous one: `gh auth switch --user <login>`. If the task fails or the code expires, start it again for a fresh code.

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

`current-user.json` is the profile a **new** session starts with. Read the date with `bash .claude/hooks/get-datetime.sh full`.

## Perfil de la sesión

Cada sesión de Claude Code queda asociada al perfil que era el current-user cuando arrancó, y lo conserva aunque `current-user.json` cambie (otra sesión, un `gh auth switch`). Ése es su `<user-root>`: `python3 .claude/skills/shared/scripts/sesion_perfil.py raiz`. La asociación la escribe el SessionStart en `_data/sesiones/<session_id>.json`; `entrar` y `cambiar` la mueven en la sesión donde corren (`sesion_perfil.py asociar --github-id <id>`), y las demás sesiones no se enteran.

`context_sync.py push` publica con el perfil de la sesión. Si `current-user.json` dice otro, el hook `perfil-push.py` pregunta antes; si el operador quiere el otro, `--perfil <github-id>`. El ciclo automático, que no puede preguntar, trae el repo de la sesión pero no lo publica. Ver [ADR 0031](../../../../docs/adr/0031-la-sesion-conserva-su-perfil.md).
