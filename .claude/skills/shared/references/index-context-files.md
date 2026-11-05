# Archivos de contexto L0/L1

Qué audita `/awi:index-audit` y qué escribe `/awi:index-fix`, según la convención de [navegación OpenViking](../../../../_system/_agentic-workflow-integrator/navigation-patterns.md).

## Context files

| File | Level | Format | When required |
|------|-------|--------|---------------|
| `.abstract.md` | L0 | Plain text, one sentence, no frontmatter | Every meaningful folder — **ERROR** if missing |
| `.overview.md` | L1 | Markdown with heading, folder map, conventions | Folders with 3+ subfolders or non-obvious structure — **WARNING** if missing |

## Discover all folders

```bash
find _system -mindepth 1 -type d | sort
find _data/users -mindepth 1 -maxdepth 3 -type d | sort
find _data/organizations -mindepth 1 -maxdepth 3 -type d | sort
```

**Leave out of the audit and the writing:**
- Roots of separately cloned repos inside `_data/organizations/<name>/codebase/` or `_data/organizations/<name>/documentation/` — they have their own indexes
- `node_modules/`, `.git/`, `.claude/`
- Folders with only a single file and no subfolders (check at runtime)
- Paths of repos that are declared but not materialised (empty directories)

## Audit

For each folder, check presence of `.abstract.md` and `.overview.md`:

```
FOLDER                                          .abstract.md   .overview.md
_system/                                        OK             OK
_data/users/                                    OK             —
_data/users/<github-id>/                        OK             OK
_data/organizations/                            OK             —
_data/organizations/<name>/agenda/              OK             OK
...
```

Then print counts:
- **Errors** (missing `.abstract.md`): N
- **Warnings** (missing `.overview.md` in complex folders): N
- **OK**: N

If everything is present, say so clearly.
