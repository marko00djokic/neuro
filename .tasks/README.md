# Tasks

One folder per task, feature, bug or GitHub issue: `.tasks/YYYY-MM-DD-short-name/` (the date the task was opened).

| File | Content | Required |
|---|---|---|
| `01-task.md` | Goal, scope, acceptance criteria, status, issue link | always |
| `02-analyze.md` | Findings, constraints, pitfalls; root cause for a bug | if there is something to record |
| `03-plan.md` | Steps with checkboxes; also the progress record | if more than one step |
| `04-result.md` | What was delivered, deviations, leftovers; max 20 lines | when closing |

More numbered files (`05-...`) are fine when needed.

## Rules
- `01-task.md` starts with `Status: open | active | done | dropped` and `Issue: #N | #N to #M | none`.
- Only one task is active at a time, and `docs/STATUS.md` names it.
- For a GitHub issue, copy the essentials into `01-task.md` so nobody has to fetch it again. A task may have one issue per plan step; list them all. Branches and PRs: `docs/WORKFLOW.md`.
- When closing, move lasting knowledge to `docs/`. After that the folder is an archive: read it only when something points to it.
