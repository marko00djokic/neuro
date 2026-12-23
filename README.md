# neuro

`neuro` fills the terminal with a convincing picture of an AI model at work: weights loading, a training run, answers appearing token by token, with logs, charts, a heatmap and GPU metrics.

**It is a simulation.** Nothing is trained or computed, no model exists, and nothing is read from your GPU, network or files. The camera is used only when you turn on recording. All names, addresses and numbers are made up.

## Install
Needs Linux, Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/marko00djokic/neuro.git
cd neuro
uv tool install --editable .
```

The clone has to stay where it is, because the command runs from it. To remove the command: `uv tool uninstall neuro`.

## Use
```sh
neuro                  # stops by itself after 5 hours
neuro --duration 90s   # or "10m", "1h30m"; 0 = never
neuro --seed 7         # the same show every time
neuro --config my.toml
neuro --camera         # record the camera from the start
```

| In the app | |
|---|---|
| `stop` + Enter, Ctrl+C, Ctrl+Q | asks, then leaves |
| `camera` / `camera stop` + Enter | starts / finishes a camera recording |
| `help` + Enter | lists the commands |
| in the question: `y` / `n`, Esc | leave / keep running |

From 120x35 characters you get the full layout. Smaller terminals show the log, the generated text, the progress bar and the command line.

## Record the camera
Needs FFmpeg: `sudo apt install ffmpeg`.

Type `camera`, or start with `neuro --camera`. The red `● REC` indicator in the top line is temporarily off; the log shows when recording starts and ends. Videos go to `~/Videos/neuro` as `camera-<date>_<time>.mkv`, without sound. Leaving the app in any way finishes the file.

Camera, size, quality, folder and automatic start are in the `[camera]` part of `config.toml`.

## Configure
Every option is explained in [`config.toml`](config.toml): which segments run, in what order, for how long and how fast, and details such as the model name or the number of layers.

`theme` changes the colors:

| `theme` | Look |
|---|---|
| `"matrix"` | green; the default |
| `"amber"` | an old amber monitor |
| `"ice"` | blue and violet |

Edit that file, or copy it to `~/.config/neuro/config.toml`. The first one found is used: `--config`, then `~/.config/neuro/config.toml`, then the file in the clone. A mistake is reported with the file, the key and the reason.

If it uses too much CPU, lower `chart_fps` and `log_fps`.

## Develop
```sh
uv sync
uv run neuro
uv run pytest -q
uv run ruff check --fix . && uv run ruff format .
```

Start with [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Changes go through an issue, a branch and a pull request: [`docs/WORKFLOW.md`](docs/WORKFLOW.md).
