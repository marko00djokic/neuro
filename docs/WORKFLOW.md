# GitHub workflow

Nobody commits to `main`. Every change goes issue -> branch -> PR -> merge.

1. **Issue.** One per plan step or bug, with a "Done when" line. `gh issue create -t "..." -l enhancement|bug|documentation -m <milestone>`
2. **Branch** from a fresh `main`: `git switch main && git pull && git switch -c <type>/<issue>-<short-name>`
   Types: `feat`, `fix`, `docs`, `chore`. Example: `feat/3-config`.
3. **Commit** in small steps with short imperative messages. Tests and lint pass before every commit. Tick the step in `03-plan.md` on the same branch.
4. **PR.** `git push -u origin HEAD && gh pr create`. The title is imperative; the body says what changed, how it was checked, and has `Closes #N`.
5. **Merge** once the step's check passes: `gh pr merge --squash --delete-branch`. Then update local `main`.

## Rules
- One issue per branch, one branch per PR. Start the next branch after the previous PR is merged; do not stack branches.
- Never force-push `main`, and never merge with failing tests or lint.
- The agent may commit to branches, open PRs and merge them into `main` (agreed with the user on 2026-12-22).
- The only direct commit on `main` is the initial `.gitignore`, because a PR needs a base branch.
