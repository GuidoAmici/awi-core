---
name: awi:org-new
description: Creates a new organization from scratch — scaffolds agenda/, documentation/ and codebase/, creates its GitHub repo, and registers it in the manifest. Usage: /awi:org-new <name>
---

# /awi:org-new — New organization

To bring in an org that already has a repo, use `/awi:org-import`.

## Get the name

If ARGUMENTS has a value, use it as `<name>`. If it is empty, ask:

```
What is the organization name? (e.g. acme-corp, my-client, partner-name)
```

## Scaffold

```bash
python3 .claude/skills/awi:org-new/scripts/init_org.py <name>
```

Creates under `_data/organizations/<name>/`:
```
agenda/
  tasks/   projects/  people/   ideas/
  daily/   weekly/    outputs/  planning/
  user-profile-inference/
  .abstract.md   .overview.md
documentation/
  .abstract.md
codebase/
CLAUDE.md
.gitignore
```

Runs `git init` + initial commit inside the new repo.

## Create the GitHub repo

`<login>` is the `login` field of `_data/users/current-user.json`. Ask:

```
Create a GitHub repo for <name>? (y/n)
```

- **Yes** →
  ```bash
  gh repo create <login>/<name> --private --description "<name> workspace"
  git -C _data/organizations/<name> remote add origin https://github.com/<login>/<name>.git
  git -C _data/organizations/<name> push -u origin main
  ```
- **No** → skip this and the registration: the manifest needs the remote URL.

## Register in the manifest

Only if the GitHub repo was created. The repo is already on disk with its remote; `_data/` is in `.gitignore` and nothing there is versioned from the root.

Add the entry to `user-submodules.json` with its `url`, `path` and `branch`.

## Confirm

Output:

```
<name> organization ready.

  _data/organizations/<name>/agenda/         ← tasks, projects, people, daily, weekly, outputs
  _data/organizations/<name>/documentation/  ← context files, topic folders
  _data/organizations/<name>/codebase/       ← each codebase is cloned here

Next step:
  - Add codebase repos: declare them in the org's `codebases.json`, then clone them into `_data/organizations/<name>/codebase/<app>`
```

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:org-new <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
