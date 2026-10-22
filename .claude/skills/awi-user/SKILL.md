---
name: awi-user
description: Unified user management. View current user, switch users, log in/out, create new users. Materialises the my-awi-user GitHub repo by clone under _data/users/<github-id>/.
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi-user — User Management

One skill for all user operations.

---

## On Invoke

1. Get current date:
   ```bash
   bash .claude/hooks/get-datetime.sh full
   ```
2. Read `_data/users/current-user.json` (may not exist).
3. Display status and menu.

**Status line:**

If logged in:
```
Logged in as: <name> (@<login>) — _data/users/<github-id>/
```

If not:
```
No user logged in.
```

**Menu:**
```
1. User preferences
2. Change user
3. Log out
```

_(Show option 3 only if a user is logged in.)_

---

## Option 1 — User Preferences

Read `_data/users/<github-id>/awi-user-profile.md`. Display Preferences and Long-term patterns sections. Ask if operator wants to edit anything. If yes, use Write to update the file and push the change (see Sync Procedure).

---

## Option 2 — Change User

Show submenu:
```
2a. Switch to a logged user
2b. Log in (authenticate this machine)
2c. Create new user
```

---

### 2a — Switch to Logged User

Find the other users already materialised — the directories under `_data/users/`
that hold a cloned repo and are not the current user:

```bash
for d in _data/users/*/; do
  [ -d "$d/.git" ] && basename "$d"
done
```

Filter out the current `<github-id>`. Present the available logins.

If none found: "No other users registered. Use 2b to log in."

**If current user exists:**
1. Run Sync Procedure for current user.
2. Run Deactivate Procedure for current user.

**Activate selected user** — materialise their repo if it is not already there:
```bash
[ -d _data/users/<new-id>/.git ] \
  || git clone https://github.com/<new-login>/my-awi-user.git _data/users/<new-id>
```

Update `_data/users/current-user.json` (see format below). Load and display session primer from `_data/users/<new-id>/awi-user-profile.md`.

**After activating the new user, run Config Regeneration.**

---

### 2b — Log In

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

3. If `_data/users/<id>/` already initialized — just update `current-user.json` and load. Skip steps 4–6.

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

6. Write `_data/users/current-user.json`:
   ```json
   {
     "user": "_data/users/<id>/",
     "github-id": "<id>",
     "login": "<login>",
     "since": "<YYYY-MM-DD>"
   }
   ```

7. Display session primer from `awi-user-profile.md`.

---

### 2c — Create New User

Run steps 1–6 from 2b (auth + repo setup). Then run profile interview — ask **one question at a time**, wait for each answer:

1. "What is your role or main area of responsibility?"
2. "How do you prefer to work? (e.g. async vs sync, detail-oriented vs big-picture, structured vs flexible)"
3. "What topics or domains are you most interested in?"
4. "Any preferences on how Claude should communicate with you? (tone, language, response length)"

Populate `_data/users/<id>/awi-user-profile.md` with answers under `## Preferences`. Commit and push.

---

## Option 3 — Log Out

1. Run Sync Procedure for current user.
2. Run Config Regeneration (generates a clean derived state for the next user).
3. Run Deactivate Procedure for current user.
4. Delete `_data/users/current-user.json`.
5. Output:
   ```
   Logged out @<login>. Run /awi-user to log in again.
   ```

---

## Sync Procedure

Push current user's uncommitted data to GitHub before any user switch or logout:

```bash
cd _data/users/<github-id>
git add -A
git diff --cached --quiet || git commit -m "awi-user: sync"
git push origin only
cd -
```

If push fails: warn operator and ask whether to proceed anyway. Never proceed silently on push failure.

---

## Deactivate Procedure

Makes the user's local data inaccessible without deleting the GitHub repo:

1. Remove the local clone. The GitHub repo is untouched, so logging back in
   re-materialises it:
   ```bash
   rm -rf _data/users/<github-id>
   ```


---

## Config Regeneration

Regenerates instance-level derived configs by reading the incoming user's `user-config.json`
and the active org config files. Run this after activating a new user (switch) and before
deactivating the current user (logout).

```bash
python3 .claude/skills/awi-initialize/scripts/init_orgs.py
```

This materialises what the new user's `user-submodules.json` declares, without
prompting or writing to `user-config.json`. See `/awi-initialize` for full regeneration flow and exit codes.

---

## current-user.json Format

```json
{
  "user": "_data/users/<github-id>/",
  "github-id": "<github-id>",
  "login": "<login>",
  "since": "<YYYY-MM-DD>"
}
```

`user:` field is the `<user-root>` used by all other skills to resolve `<agenda-base>`.

---

## Logging

At the end of this skill — regardless of outcome — log the invocation:

```bash
python3 .claude/skills/shared/scripts/log_command.py awi-user <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
