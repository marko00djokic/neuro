# ui (`ui/`)

The only package that imports Textual. `NeuroApp` owns the clock, passes events to the panels and handles every exit.

## Parts
- `app.py`: two timers, `log_fps` for simulation, log, output and progress, and `chart_fps` for tiles, charts and heatmap
- `panels.py`: widgets; `use(...)` starts a panel over for a new main segment, `add`/`show` take events, `draw` repaints
- `views.py`: which chart, tiles and grid each main segment shows
- `theme.py`: all colors, for the stylesheet and for text built in code
- `stop_dialog.py`: the yes/no question

## Pitfalls
- The first resize arrives before `on_mount`, so panels are created in the constructor.
- The theme is registered in the constructor too, because the stylesheet uses its variables.
- `App.query` searches the top screen, which is the dialog while it is open. Use the attributes.
- `Static.update` needs `layout=False`, or every update lays out the whole screen. `RichLog` does the same, so it is not used.
- Do not name an attribute `_name`; Textual uses it.
- plotext forgets nothing between draws: call `clear_figure()` first, then set scales again.
- Segments get at most one second per tick, so nothing is replayed after a suspended laptop. The countdown gets the real time.
- When the terminal window is closed, `cli.py` redirects the dead output so that the exit code stays 0.

## Tests
`test_app.py` and `test_layout.py` use `run_test`. `test_terminal.py` runs the real program in a pseudo terminal and compares the terminal settings before and after.
