---
name: awi:index-fix
description: Creates or updates .abstract.md and .overview.md across _system/ and _data/. Use after moving or restructuring folders, materialising an org, or when context files look stale. Usage: /awi:index-fix
allowed-tools: Read, Write, Bash, Glob
model: sonnet
---

# /awi:index-fix — Fix context files

Run the discovery and the audit in [Archivos de contexto L0/L1](../shared/references/index-context-files.md). Then, for every folder:

1. List its direct contents and read its existing `.abstract.md` and `.overview.md`.
2. Decide:
   - **Create** — the required file is missing.
   - **Update** — it references old paths or wrong names, or misses subfolders added since it was written.
   - **Skip** — it accurately reflects the current contents.

### Writing `.abstract.md` (L0)

- One sentence only. No frontmatter. No heading.
- Describe *what the folder contains*, not how to use it.
- Start with the noun — not "This folder contains…"
- Match voice of existing abstracts:
  - `Atomic work items with status, owner, and product/app/feature context — the lowest level of the task hierarchy.`
  - `Unscoped concepts and feature ideas not yet promoted to projects or tasks — the inbox for future work.`

### Writing `.overview.md` (L1)

Only for folders with 3+ subfolders or non-obvious rules:

```markdown
# <folder-path> — Overview

<1–2 sentence summary of purpose and scope>

## Folder map

| Folder / File | Purpose |
|---|---|
| `subfolder/` | What it contains |
| `key-file.md` | What it is |

## Conventions

<Naming rules, frontmatter requirements, or workflow rules specific to this folder.>
```

- Use vault path as heading (e.g., `# _system/chief-of-staff — Overview`)
- Omit **Conventions** section if no real rules exist
- Keep under ~30 lines

### Codebase app pointer stubs

Each codebase cloned into `_data/organizations/<name>/codebase/` gets `.abstract.md` as a pointer stub:

```
Context: _data/organizations/<name>/documentation/<app>.md
```

Discover the cloned codebase folders at runtime:
```bash
for d in _data/organizations/*/codebase/*/; do [ -d "$d/.git" ] && echo "$d"; done
```

### Roots of cloned repos

Each `_data/organizations/<name>/` is a cloned repo. If its content is on disk, index it; if it is declared but not materialised, skip it.

### After writing

```bash
git status --short | grep -E "\.abstract\.md|\.overview\.md"
```

Report summary:

| Tree | Created | Updated | Skipped |
|------|---------|---------|---------|
| `_system/` | N | N | N |
| `_data/users/` | N | N | N |
| `_data/organizations/` | N | N | N |

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:index-fix <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
