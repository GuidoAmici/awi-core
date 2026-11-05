---
name: awi:org-import
description: Imports an organization from an existing GitHub repo — clones it, registers it in the manifest, and scaffolds only the AWI structure it lacks. Usage: /awi:org-import <name>
---

# /awi:org-import — Import an organization

To start an org from scratch, use `/awi:org-new`.

## Get the name

If ARGUMENTS has a value, use it as `<name>`. If it is empty, ask:

```
What is the organization name? (e.g. acme-corp, my-client, partner-name)
```

## Get the repo URL

Ask:
```
GitHub repo URL for <name>? (e.g. https://github.com/<login>/acme-corp)
```

If `<name>` cannot be confirmed from the URL, ask:
```
Use "<name>" as the local folder name? (y / enter different name)
```

## Register in the manifest

Materialise it by clone. `_data/` is in `.gitignore` and nothing under it is versioned from the root.

```bash
git clone <url> _data/organizations/<name>
```

Then add the entry to `user-submodules.json` with its `url`, `path` and `branch`.

## Scaffold the missing AWI structure

```bash
python3 .claude/skills/awi:org-import/scripts/import_client.py <name>
```

Checks for missing AWI folders/files under `_data/organizations/<name>/` and creates only what's absent — never overwrites existing content. Commits additions if anything was created.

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
python3 .claude/skills/shared/scripts/log_command.py awi:org-import <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
