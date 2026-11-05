---
name: awi:user-create
description: Creates a new AWI user — sets up my-awi-user and interviews them to fill in the profile. Usage: /awi:user-create
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi:user-create — Create a user

1. Run [Authenticate and materialise](../shared/references/user-session.md#authenticate-and-materialise).
2. Run the profile interview. Ask **one question at a time**, waiting for each answer:
   1. "What is your role or main area of responsibility?"
   2. "How do you prefer to work? (e.g. async vs sync, detail-oriented vs big-picture, structured vs flexible)"
   3. "What topics or domains are you most interested in?"
   4. "Any preferences on how Claude should communicate with you? (tone, language, response length)"
3. Populate `_data/users/<id>/awi-user-profile.md` with the answers under `## Preferences`. Commit and push.

## Logging

```bash
python3 .claude/skills/shared/scripts/log_command.py awi:user-create <outcome>
```

`<outcome>`: `completed` | `skipped` | `errored`
