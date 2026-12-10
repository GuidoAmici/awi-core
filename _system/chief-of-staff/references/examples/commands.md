# Commands & Skills Reference

## Quick Reference

| Command | Purpose | Example |
|---------|---------|---------|
| `/awi:user entrar <username>` | Load user profile for session | `/awi:user entrar guido` |
| `/awi:new <text>` | Quick capture — classify and file | `/awi:new call John about project by Friday` |
| `/awi:despertada <org>` | Resume an org's scheduled work from its `agenda/estado.md` | `/awi:despertada newhaze` |
| `/awi:wrap-session` | End-of-session ritual | `/awi:wrap-session` |
| `/awi:init` | Clone every repo the manifests declare | `/awi:init` |

---

## `/awi:new` — Quick Capture

Parses natural language, classifies entities, creates linked files.

**Input:** "New project with John Smith for marketing outbound, need landing page"

**Creates:**
- `<user-root>agenda/people/john-smith.md` (if doesn't exist)
- `<user-root>agenda/projects/marketing-outbound.md` (linked to John Smith)
- `<user-root>agenda/tasks/create-landing-page.md` (linked to project)

---

Los rituales de agenda (`today`, `week`, `quarter`, `year`, `history`) se archivaron: `git checkout archivo/rituales-2026-12 -- .claude/skills/awi:<nombre>` los recupera.
