import subprocess
import sys

import pytest

from neuro.cli import build_parser, main, resolve_config
from neuro.core import config
from neuro.core.config import Config, ConfigError, find_config, load_config, parse_duration


@pytest.fixture
def write(tmp_path):
    def _write(text, name="test.toml"):
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    return _write


@pytest.mark.parametrize(
    ("text", "seconds"),
    [("90s", 90), ("10m", 600), ("1h30m", 5400), ("1h2m3s", 3723), ("0", 0), (" 5M ", 300)],
)
def test_duration(text, seconds):
    assert parse_duration(text) == seconds


@pytest.mark.parametrize("value", ["", "10", "m", "-5s", "1.5h", "5s1m", 90, True, None])
def test_bad_duration(value):
    with pytest.raises(ValueError, match="not a duration"):
        parse_duration(value)


def test_lookup_order(monkeypatch, tmp_path, write):
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.setattr(config, "REPO_ROOT", repo)
    assert find_config() is None
    assert load_config() == Config()

    (repo / "config.toml").write_text("")
    assert find_config() is None  # not a neuro checkout
    (repo / "pyproject.toml").write_text("")
    assert find_config() == repo / "config.toml"

    user = write("", "user.toml")
    monkeypatch.setattr(config, "USER_CONFIG", user)
    assert find_config() == user

    explicit = tmp_path / "explicit.toml"
    assert find_config(explicit) == explicit


def test_current_directory_is_ignored(monkeypatch, tmp_path):
    (tmp_path / "config.toml").write_text("other_project = true")
    monkeypatch.chdir(tmp_path)
    load_config()


def test_repo_file_matches_defaults():
    assert load_config(config.REPO_ROOT / "config.toml") == Config()


def test_repo_file_lists_every_option():
    import tomllib

    def keys(data, prefix=""):
        for key, value in data.items():
            yield prefix + key
            if isinstance(value, dict):
                yield from keys(value, f"{prefix}{key}.")

    data = tomllib.loads((config.REPO_ROOT / "config.toml").read_text())
    assert set(keys(data)) == set(keys(Config().model_dump()))


@pytest.mark.parametrize(
    ("text", "key", "reason"),
    [
        ("[app]\nspeeed = 1", "app.speeed", "unknown key"),
        ("[segments.traning]", "segments.traning", "unknown key"),
        ("[segments.telemetry]\nduration = '5s'", "segments.telemetry.duration", "unknown key"),
        ("[app]\nlog_fps = 0", "app.log_fps", "greater than or equal to 1 (got 0)"),
        ("[app]\nlog_fps = '15'", "app.log_fps", "valid integer"),
        ("[app]\nduration = 'soon'", "app.duration", "not a duration"),
        ("[app]\nsequence = ['telemetry']", "app.sequence[0]", "'model_load'"),
        ("[segments.training]\nduration = '0'", "segments.training.duration", "greater than 0"),
        ("[segments.training]\nspeed = inf", "segments.training.speed", "(got inf)"),
    ],
)
def test_mistakes_name_file_key_and_reason(write, text, key, reason):
    path = write(text)
    with pytest.raises(ConfigError) as error:
        load_config(path)
    message = str(error.value)
    assert message.startswith(f"{path}:")
    assert f"  {key}: " in message
    assert reason in message


def test_unreadable_files(tmp_path, write):
    with pytest.raises(ConfigError, match="cannot read"):
        load_config(tmp_path / "missing.toml")
    with pytest.raises(ConfigError, match="cannot read"):
        load_config(tmp_path)
    with pytest.raises(ConfigError, match="not valid TOML"):
        load_config(write("[app"))
    binary = tmp_path / "binary.toml"
    binary.write_bytes(b"\xff\xfe")
    with pytest.raises(ConfigError, match="not valid TOML"):
        load_config(binary)


def test_command_line_overrides_the_file(write):
    path = write("[app]\nduration = '5m'\nseed = 3\nlog_fps = 20")
    args = build_parser().parse_args(["--config", str(path), "--duration", "20s", "--seed", "7"])
    app = resolve_config(args).app
    assert (app.duration, app.seed, app.log_fps) == (20, 7, 20)
    app = resolve_config(build_parser().parse_args(["--config", str(path), "--duration", "0"])).app
    assert (app.duration, app.seed) == (0, 3)


@pytest.mark.parametrize("option", [["--duration", "x"], ["--seed", "-1"], ["--seed", "x"]])
def test_bad_option_exits_with_2(option, capsys):
    with pytest.raises(SystemExit) as error:
        main(option)
    assert error.value.code == 2
    assert option[0] in capsys.readouterr().err


def test_mistake_exits_with_2_without_a_traceback(write):
    path = write("[app]\nnope = 1")
    result = subprocess.run(
        [sys.executable, "-m", "neuro.cli", "--config", str(path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert result.stderr == f"neuro: {path}: invalid settings\n  app.nope: unknown key\n"
    assert result.stdout == ""
