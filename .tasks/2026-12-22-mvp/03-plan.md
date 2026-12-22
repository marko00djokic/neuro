# Implementation plan

For the executing agent. Read `CLAUDE.md`, `docs/ARCHITECTURE.md` and `02-analyze.md` first; the design and interfaces are there and are not repeated here.

**How to work**
- Go in order. A step is done when its check passes; then tick it and commit. Issue #N is step N.
- One branch and PR per step, as in `docs/WORKFLOW.md`. Never commit to `main`.
- Make small decisions yourself and record lasting ones in `docs/DECISIONS.md`. Ask the user only about a change in scope, a new runtime dependency, or anything needing sudo.
- If you stop midway, write the exact stopping point in `docs/STATUS.md`.

## Phase 1: skeleton
- [x] **1. Git.** The repo is already cloned with `origin` set, but has no commits. The local branch is `main`, but the empty GitHub repo has `main2` as its default branch; push with `git push -u origin main`, then make sure the GitHub default is `main` (`gh repo edit --default-branch main`). Write a `.gitignore` (Python, `.venv`, tool caches, `.claude/settings.local.json`, `recordings/`). Commit the existing docs and push.
  Check: the docs are visible on GitHub.
- [x] **2. Package.** `pyproject.toml` with a `src` layout, package `neuro`, script `neuro = "neuro.cli:main"`, Python >= 3.12, dependencies from `02-analyze.md`, dev tools in a dev group, ruff and pytest settings (`asyncio_mode = "auto"`). Commit `uv.lock`. Add `cli.py` with `--version`.
  Check: `uv run neuro --version`, pytest and ruff pass.

## Phase 2: core
- [x] **3. Config.** `core/config.py` and the root `config.toml` with every option commented. CLI options: `--config`, `--duration`, `--seed`; they override the file.
  Check: tests for durations, lookup order, unknown key, invalid value, and exit code 2 without a traceback.
- [x] **4. Events, segment base, scheduler, countdown.** No UI. Test with small fake segments defined in the tests.
  Check: tests for order, repeat, parallel background lane, disabled segments, speed, same seed giving the same events, and an empty main sequence not crashing.
- [x] **5. App shell and exits.** Header (title, elapsed, remaining), log panel, input line that has focus on start. `stop` ignores case and surrounding spaces; `help` lists commands; anything else logs "unknown command". Dialog: Yes/No buttons, `y`/`n` keys, Esc means no, "No" focused by default. Implement the whole "Exits" table.
  Check: `run_test` tests for each keyboard exit, the "no" path, a second Ctrl+C with the dialog open, and the timer firing with the dialog open. Test SIGTERM on the real process and confirm that the terminal is restored.
- [x] **6. First segment.** `network_log`, end to end from config to screen. Push.
  Check: `uv run neuro --duration 20s` shows moving logs and exits by itself with code 0.

## Phase 3: simulation
- [x] **7. Panels.** Line chart, heatmap, stat tiles, progress bar. Full layout from 120x35: logs on the left, charts and tiles on the right, input at the bottom. Below that size hide the charts first and keep logs, progress and input.
  Check: `run_test` at 80x24, 120x35 and 200x50, plus a live resize, without errors.
- [x] **8. `telemetry`.** Values drift smoothly instead of jumping, and relate to each other: more load means more power and, with a delay, more heat.
- [x] **9. `model_load`.** Shards of a fictional model with plausible names, shapes and sizes. Progress reaches 100% as the segment ends, for any configured duration.
- [x] **10. `training`.** Loss falls with noise and rare spikes; learning rate has warmup and decay; occasional evaluation and checkpoint lines.
- [x] **11. `inference`.** Token stream, tokens per second, heatmap that changes over time. Push.
  Check for 8 to 11: each has a test for determinism, value ranges and its config options.
- [x] **12. Look.** One finished dark theme, `matrix`: consistent colors, clear log levels, uneven log rhythm with bursts and pauses. Text should be dense and technical, and vary enough that repetition is not obvious within a few minutes.
  Check: save a screenshot from `run_test` for each main segment, look at it, and fix what looks wrong.
- [ ] **13. Endurance.** Run 30 minutes in a real or pseudo terminal at 120x35 and sample memory and CPU.
  Check: limits from `01-task.md` hold, and memory is flat after the first 5 minutes. If CPU is too high, lower `chart_fps` first.

## Closing
- [ ] **14. Install and document.** `uv tool install --editable .`, then run `neuro` from another directory. Write `README.md` (what it is, stating that it is a simulation; install, usage, config) and `docs/modules/` files for config, scheduler, UI and segments.
- [ ] **15. Close.** Go through the acceptance criteria in `01-task.md` one by one and tick only what you verified. Write `04-result.md`, set the task to `done`, update `docs/STATUS.md` and `docs/ROADMAP.md`, commit and push. Tell the user in Serbian what works, what does not, and how to start it.
