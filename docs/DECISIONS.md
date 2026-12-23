# Decisions

One entry per lasting choice, newest last. If one is reversed, mark the old entry as replaced.

1. **Python + Textual** (2026-12-22). Agreed with the user. Python and uv were already installed; Go and Rust save memory but were not worth the slower development. A small Textual prototype used about 43 MB.
2. **FFmpeg as a separate process for recording** (2026-12-22). Agreed with the user. Keeps the UI smooth and covers screen, camera and audio.
3. **Command name `neuro`, full-screen panels, input line at the bottom** (2026-12-22). Agreed with the user.
4. **Ctrl+C opens the same dialog as `stop`** (2026-12-22). Agreed with the user. Ctrl+Q does the same, because Textual otherwise quits on it without asking.
5. **Segments do not know about the UI** (2026-12-22). They return events, so they are testable without a terminal and cheap for an agent to understand in isolation.
6. **Docs and code in English** (2026-12-22). Uses fewer tokens than Serbian. Conversation with the user stays in Serbian.
7. **Task context lives in `.tasks/`, lasting knowledge in `docs/`** (2026-12-22). `.tasks/` requested by the user. Closed tasks are not read by default.
8. **Issue, branch and PR for every step; no commits to `main`** (2026-12-22). Requested by the user. Details in `WORKFLOW.md`.
9. **Own log widget instead of `RichLog`** (2026-12-22). `RichLog` and `Static.update` lay out the whole screen on every write. Replacing the first and passing `layout=False` to the second cut CPU use from about 27% to 21% of a core.
10. **Auto-stop after 5 hours by default** (2026-12-22). Requested by the user; it was 10 minutes. The longest measured run is still 30 minutes.
11. **Camera recording before screen recording** (2026-12-22). Requested by the user. Off unless asked for by command, `--camera` or `camera.autostart`.
12. **Matroska files, `ultrafast` preset** (2026-12-22). A recording can last 5 hours: MKV survives a crash, which plain MP4 does not, and the preset halves the CPU time. Convert without loss: `ffmpeg -i in.mkv -c copy out.mp4`.
13. **Themes are built in, dark, and chosen only in the config** (2026-12-23). Three finished looks (`matrix`, `amber`, `ice`) instead of colors in the config, so that contrast can be tested. No switching while the app runs: log lines are stored already colored.
