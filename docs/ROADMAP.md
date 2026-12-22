# Roadmap

| Phase | Content | Done when | Task |
|---|---|---|---|
| 1 (done) | Docs, git, project skeleton | `uv run neuro --version` works and the repo is on GitHub | `2026-12-22-mvp` |
| 2 (done) | Core: command, config, `stop` dialog, auto-stop | App starts, stops by command and by timer, and leaves the terminal clean | `2026-12-22-mvp` |
| 3 (done) | Five segments and charts | Full simulation runs for 30 minutes without errors or memory growth | `2026-12-22-mvp` |
| 4 | Themes and visual polish | At least three themes selectable in the config | not created |
| 5a | Screen recording | `record` / `record stop` produce a playable video | not created |
| 5b | Camera recording | Camera to file, alone or over the screen recording | not created |

Phases 4 and 5 each get their own task folder when they start.

## Notes for phase 5
- Run FFmpeg as a separate process, controlled from `src/neuro/capture/`. The UI must never wait on it.
- The development machine runs X11, so `x11grab` applies. FFmpeg is not installed; the user has to install it with sudo.
- `/dev/video0` to `/dev/video3` exist. Which one is the actual camera has not been checked.
- Hardware encoding on the Radeon GPU (VAAPI) has not been tested.
- Always show a visible indicator while recording.
