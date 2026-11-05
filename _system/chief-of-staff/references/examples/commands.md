# Commands & Skills Reference

## Quick Reference

| Command | Purpose | Example |
|---------|---------|---------|
| `/awi:user-login <username>` | Load user profile for session | `/awi:user-login guido` |
| `/awi:new <text>` | Quick capture — classify and file | `/awi:new call John about project by Friday` |
| `/awi:today` | Generate daily plan from due tasks | `/awi:today` |
| `/awi:week` | Weekly plan with task scheduling | `/awi:week` |
| `/awi:quarter` | Quarterly goals and milestones | `/awi:quarter` |
| `/awi:year` | Annual strategic plan | `/awi:year` |
| `/awi:today-end` | End of day — planned vs actual | `/awi:today-end` |
| `/awi:history` | Recent git activity | `/awi:history` |
| `/delegate <task>` | Fork terminal for autonomous work | `/delegate write the quarterly report` |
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

## `/awi:today` — Daily Planning

Generates `<user-root>agenda/daily/YYYY-MM-DD.md` with:

- **Due Today** — Tasks with today's due date
- **Overdue** — Past-due tasks with days overdue
- **Active Projects** — Projects with `status: active` and their next actions
- **Recent Activity** — Today's `cos:` commits

---

## `/awi:today-end` — End of Day

Compares planned vs actual:

1. Reads daily plan
2. Gets activity from `git log --since="8am" --grep="cos:"`
3. Updates task statuses
4. Appends review section with completed/incomplete items

---

## `/awi:week` — Weekly Plan

Generates weekly note from due tasks, active projects, and recent activity.

---

## `/awi:history` — Recent Activity

Shows last 7 days of Chief of Staff activity:

```bash
git log --since="7 days ago" --grep="cos:" --format="%ad %s" --date=short
```

---

## `/delegate` — Task Delegation

Forks terminal for autonomous work. See `delegation.md` for full setup.

---

## `/awi:user-login` — Load User Profile

Loads user file from `_data/users/`. Reads linked person profile from the active workspace's `agenda/people/`. See `_system/chief-of-staff/references/classification.md` for routing rules.

---

## `/awi:wrap-session` — End of Session

Four-step ritual:
1. Session summary
2. Daily file update (completed + added work, impulse check)
3. Observations → `user-profile-inference/` or `people/<username>.md`
4. Unsaved info sweep
