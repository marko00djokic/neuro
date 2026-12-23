# Roadmap

| Phase | Content | Done when | Task |
|---|---|---|---|
| 1 (done) | Docs, git, project skeleton | `uv run neuro --version` works and the repo is on GitHub | `2026-12-22-mvp` |
| 2 (done) | Core: command, config, `stop` dialog, auto-stop | App starts, stops by command and by timer, and leaves the terminal clean | `2026-12-22-mvp` |
| 3 (done) | Five segments and charts | Full simulation runs for 30 minutes without errors or memory growth | `2026-12-22-mvp` |
| 4 (done) | Themes and visual polish | At least three themes selectable in the config | `2026-12-23-themes` |
| 5a | Screen recording | `record` / `record stop` produce a playable video | not created |
| 5b (done) | Camera recording | Camera to file; combining it with the screen waits for 5a | `2026-12-22-camera` |

Each phase gets its own task folder when it starts. The user chose to do 5b first and skip 5a for now.

## Notes for phase 5
- Run FFmpeg as a separate process, controlled from `src/neuro/capture/`. The UI must never wait on it.
- The development machine runs X11, so `x11grab` applies. FFmpeg has to be installed by the user with sudo.
- Camera findings are in `modules/camera.md`.
- Hardware encoding on the Radeon GPU (VAAPI) has not been tested.
- Always show a visible indicator while recording.
