# Architecture

Update this file when the code differs.

## Layout
```
config.toml               user-facing settings
src/neuro/
  cli.py                  argument parsing, config loading, starts the app
  core/config.py          Pydantic models, TOML loading, duration parsing
  core/events.py          Log, Metric, Progress, Grid, Token
  core/scheduler.py       decides which segments run, collects their events
  core/countdown.py       auto-stop timer logic
  segments/base.py        Segment base class
  segments/__init__.py    registry: name -> class
  segments/<name>.py      one simulation per file
  segments/prose.py       made-up prompts and answers for `inference`
  ui/app.py               Textual app: clock, routing of events to panels, exits
  ui/panels.py            log, output, chart, heatmap, tile and progress widgets
  ui/views.py             which metrics and grid each main segment shows
  ui/theme.py             colors of every theme
  ui/stop_dialog.py       yes/no dialog
  ui/neuro.tcss           layout and colors
  capture/camera.py       records the camera with FFmpeg, a separate process
tests/
```

## Data flow
`ui/app.py` timer -> `Scheduler.tick(dt)` -> `Segment.tick(dt)` -> list of events -> panels

`ui/app.py` timer -> `Camera.poll()` -> log lines and the REC indicator

The UI owns the only clock. Core and segments receive elapsed time as `dt`, so tests run without sleeping.

## Events (frozen dataclasses)
- `Log(source, level, text)`: one line for the log panel
- `Metric(name, value, unit)`: one point; charts and stat tiles subscribe by name
- `Progress(label, fraction)`: 0.0 to 1.0
- `Grid(name, rows)`: a whole heatmap, values 0.0 to 1.0
- `Token(text)`: a piece of generated text for the output panel

## Segment contract
```python
class Segment(ABC):                        # main segments extend MainSegment
    name: ClassVar[str]                    # equals the config block name
    lane: ClassVar[Literal["main", "background"]]
    def __init__(self, cfg: SegmentConfig, rng: random.Random): ...
    def tick(self, dt: float) -> list[Event]: ...
```
- `main` segments run one after another in the order given by `app.sequence`, then repeat.
- `background` segments run all the time, in parallel with the main one.
- The scheduler ends a main segment after its `duration`, creates a fresh instance on repeat, and multiplies `dt` by the segment's `speed`.
- All randomness comes from `rng`: the same seed and the same ticks give the same events.

| Segment | Lane | Shows |
|---|---|---|
| `model_load` | main | shards, tensor shapes, quantization, progress bar |
| `training` | main | steps, falling noisy loss, learning rate, gradient norm |
| `inference` | main | token stream, tokens per second, attention heatmap |
| `telemetry` | background | simulated GPU load, VRAM, temperature, power |
| `network_log` | background | RPC, cluster sync, checkpoints; private 10.x addresses only |

### Adding a segment
1. Create `segments/<name>.py` with the class.
2. Register it in `segments/__init__.py`.
3. Add a `[segments.<name>]` block to `config.toml`, and the name to `app.sequence` if its lane is `main`.
4. For a `main` segment, add a `View` to `ui/views.py`: its chart, tiles, grid and whether it streams text.
5. Add a test and a row in `docs/modules/segments.md`.

## Config
Lookup order, first match wins; files are not merged:
1. `--config PATH`
2. `~/.config/neuro/config.toml`
3. `config.toml` in the repo root (found through the editable install)
4. Defaults in the Pydantic models

Never read `config.toml` from the current directory: `neuro` runs from anywhere, and other projects use that file name.

```toml
[app]
duration = "5h"         # auto-stop: "90s", "10m", "1h30m"; "0" = never
sequence = ["model_load", "training", "inference"]
theme = "matrix"        # or "amber", "ice"
log_fps = 15            # log and metric refresh rate
chart_fps = 3           # charts are the expensive part to draw
seed = 0                # 0 = different on every run

[camera]
autostart = false       # true = record from the start
folder = "~/Videos/neuro"

[segments.training]
enabled = true
duration = "90s"        # main lane only
speed = 1.0             # 2.0 = twice as fast
```
This is an excerpt; `config.toml` lists every option.
Unknown keys and invalid values are errors. The CLI prints the file, key and reason without a traceback, and exits with code 2.

## Exits
| Trigger | Dialog | Exit code |
|---|---|---|
| `stop` + Enter, Ctrl+C, Ctrl+Q | yes | 0 |
| Auto-stop timer, even with the dialog open | no | 0 |
| SIGTERM, SIGHUP, SIGINT from outside | no | 0 |

If the camera is recording, `cli.py` finishes the file after the UI has ended, in every case above.

The simulation keeps running behind the dialog. The terminal must be restored in every case.
