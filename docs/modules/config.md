# config (`core/config.py`)

Turns a TOML file into a frozen `Config`, or raises `ConfigError` with text meant for the user.

## Interface
- `load_config(explicit: Path | None) -> Config`: finds and validates the file; built-in defaults if there is none
- `find_config(explicit) -> Path | None`: lookup order as in `ARCHITECTURE.md`
- `parse_duration(text) -> float`: `"1h30m"` to seconds, `ValueError` otherwise; also used for `--duration`

Command line options are applied in `cli.resolve_config` (`--camera` sets `camera.autostart`), after the file has been validated.

## Adding an option
1. Add a field with limits to the segment's model.
2. Add it with a comment to `config.toml`. Tests fail if the file and the models differ in keys or default values.

## Pitfalls
- Models are strict: `log_fps = "15"` is an error. Whole numbers are accepted for decimal options.
- Durations are text only; `duration = 90` is an error. `"0"` is allowed for `app.duration` and not for segments.
- Tests must not see the developer's own file: `tests/conftest.py` replaces `USER_CONFIG`.
