# neuro

Terminal app (`neuro`) that shows a convincing full-screen simulation of an AI model at work: logs, charts, metrics. Purely visual: nothing real is computed. Later phases add screen and camera recording.

## Start of every session
1. Read `docs/STATUS.md`: current state, active task, next step.
2. Read the active task folder it names, starting with the plan (`03-plan.md`).
3. Read only the docs you need from the map below. Do not read all of `docs/` or closed tasks.

## End of every session
1. Tick finished steps in the task's `03-plan.md`.
2. Update `docs/STATUS.md` (keep it under 40 lines; replace old text, do not append a history).
3. If a module's behavior or interface changed, update its `docs/modules/<name>.md`.
4. If you made a lasting choice, add it to `docs/DECISIONS.md`.

## Map
| Need | Read |
|---|---|
| Where we are, what is next, known bugs | `docs/STATUS.md` |
| Phases and exit criteria | `docs/ROADMAP.md` |
| Modules, data flow, segment contract, config | `docs/ARCHITECTURE.md` |
| Why something is the way it is | `docs/DECISIONS.md` |
| One module in detail | `docs/modules/<name>.md` |
| Issues, branches, PRs, merging | `docs/WORKFLOW.md` |
| How task folders work | `.tasks/README.md` |

## Commands
- Install dependencies: `uv sync`
- Run from the repo: `uv run neuro`
- Install the global command: `uv tool install --editable .`
- Test: `uv run pytest -q`
- Lint and format: `uv run ruff check --fix . && uv run ruff format .`

## Rules
- Stack: Python 3.12, uv, Textual, textual-plotext, Pydantic, TOML. Ask the user before adding a runtime dependency.
- `core/` and `segments/` never import Textual. Only `ui/` does.
- Segments are simulations: no network, no subprocesses, no file writes, no reading of real user data.
- Every tunable value lives in the config, not in code.
- Every way out by keyboard goes through the yes/no dialog. Only the auto-stop timer and OS signals skip it.
- Code, comments, docs and app text are in English. Talk to the user in Serbian (Latin script).
- Tests and lint pass before every commit.
- Never commit to `main`. Work on a branch per issue and merge through a PR: `docs/WORKFLOW.md`.
