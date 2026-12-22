# MVP: working simulation

Status: done
Issue: #1 to #15 (issue number = step number in `03-plan.md`)

## Goal
The user types `neuro` in any terminal and gets a full-screen simulation of an AI model at work. It stops through `stop` with a yes/no confirmation, or by itself after a configured time.

## Scope
Phases 1 to 3 of `docs/ROADMAP.md`. Not included: extra themes, recording, camera. Do not create placeholders for them.

## Acceptance criteria
- [x] `neuro` works from any directory
- [x] Log lines, at least two charts, a heatmap, stat tiles and a progress bar all move
- [x] The three main segments take turns while the two background segments keep running
- [x] `stop`, Ctrl+C and Ctrl+Q open the dialog; "no" returns to the simulation, "yes" exits
- [x] The app stops by itself after `app.duration`
- [x] The terminal is normal after every kind of exit
- [x] Each segment can be disabled, sped up and given a duration in `config.toml`
- [x] A config mistake gives a clear message, not a traceback
- [x] Usable at 80x24; full layout from 120x35
- [x] Under 150 MB of memory, and under 25% of one CPU core on average
- [x] Tests and lint pass
