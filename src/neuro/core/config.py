"""Settings: Pydantic models, TOML loading and duration parsing."""

import re
import tomllib
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

USER_CONFIG = Path("~/.config/neuro/config.toml")
REPO_ROOT = Path(__file__).resolve().parents[3]

_DURATION = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?")


class ConfigError(Exception):
    """A problem with the settings, worded for the user."""


def parse_duration(value: Any) -> float:
    """Turn "90s", "10m", "1h30m" or "0" into seconds."""
    text = value.strip().lower() if isinstance(value, str) else ""
    if text == "0":
        return 0.0
    match = _DURATION.fullmatch(text)
    if not text or match is None:
        raise ValueError(f'{value!r} is not a duration; use text such as "90s", "10m" or "1h30m"')
    hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return float(hours * 3600 + minutes * 60 + seconds)


Duration = Annotated[float, BeforeValidator(parse_duration), Field(ge=0)]
SegmentDuration = Annotated[float, BeforeValidator(parse_duration), Field(gt=0)]
MainSegmentName = Literal["model_load", "training", "inference"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False)


class AppConfig(_Model):
    duration: Duration = 18_000.0
    sequence: list[MainSegmentName] = ["model_load", "training", "inference"]
    theme: Literal["matrix", "amber", "ice"] = "matrix"
    log_fps: int = Field(default=15, ge=1, le=60)
    chart_fps: int = Field(default=3, ge=1, le=30)
    log_lines: int = Field(default=1000, ge=100, le=100_000)
    chart_points: int = Field(default=240, ge=10, le=5000)
    seed: int = Field(default=0, ge=0)


def _absolute_folder(value: str) -> str:
    # neuro runs from any directory, so a relative folder would end up anywhere.
    if not value.startswith(("/", "~/")):
        raise ValueError('must start with "/" or "~/"')
    return value


class CameraConfig(_Model):
    autostart: bool = False
    device: str = Field(default="/dev/video0", min_length=1)
    input_format: Literal["mjpeg", "yuyv422"] = "mjpeg"
    width: int = Field(default=1280, ge=160, le=3840)
    height: int = Field(default=720, ge=120, le=2160)
    fps: int = Field(default=30, ge=1, le=60)
    folder: Annotated[str, AfterValidator(_absolute_folder)] = "~/Videos/neuro"
    preset: Literal["ultrafast", "superfast", "veryfast", "faster", "medium"] = "ultrafast"
    crf: int = Field(default=23, ge=0, le=51)


class SegmentConfig(_Model):
    """Options that every segment has."""

    enabled: bool = True
    speed: float = Field(default=1.0, gt=0, le=100)


class MainSegmentConfig(SegmentConfig):
    """Segments that take turns also have a length."""

    duration: SegmentDuration = 60.0


class ModelLoadConfig(MainSegmentConfig):
    duration: SegmentDuration = 45.0
    model: str = Field(default="helix-70b", min_length=1, max_length=40)
    layers: int = Field(default=80, ge=1, le=500)
    hidden_size: int = Field(default=8192, ge=64, le=65_536)
    shards: int = Field(default=30, ge=1, le=999)
    quantization: Literal["q4", "q8", "fp16", "bf16"] = "q8"
    lines_per_second: float = Field(default=4.0, gt=0, le=50)


class TrainingConfig(MainSegmentConfig):
    duration: SegmentDuration = 90.0
    steps_per_second: float = Field(default=4.0, gt=0, le=60)
    layers: int = Field(default=24, ge=1, le=200)
    start_loss: float = Field(default=10.8, gt=0, le=100)
    final_loss: float = Field(default=1.9, gt=0, le=100)
    learning_rate: float = Field(default=3e-4, gt=0, le=1)
    warmup: float = Field(default=0.08, ge=0, lt=1)
    spike_chance: float = Field(default=0.008, ge=0, le=1)
    eval_every: int = Field(default=50, ge=1)
    checkpoint_every: int = Field(default=120, ge=1)
    lines_per_second: float = Field(default=2.0, gt=0, le=50)


class InferenceConfig(MainSegmentConfig):
    duration: SegmentDuration = 60.0
    tokens_per_second: float = Field(default=26.0, gt=0, le=500)
    context: int = Field(default=32_768, ge=100, le=10_000_000)
    lines_per_second: float = Field(default=1.5, gt=0, le=50)


class TelemetryConfig(SegmentConfig):
    samples_per_second: float = Field(default=2.0, ge=0.1, le=20)
    vram_gb: float = Field(default=80.0, gt=0, le=10_000)
    max_power: float = Field(default=700.0, gt=0, le=10_000)
    max_temp: float = Field(default=84.0, ge=50, le=100)
    report_every: float = Field(default=6.0, ge=0.5, le=3600)


class NetworkLogConfig(SegmentConfig):
    lines_per_second: float = Field(default=3.0, gt=0, le=50)
    nodes: int = Field(default=64, ge=2, le=1000)
    incident_chance: float = Field(default=0.02, ge=0, le=1)


class SegmentsConfig(_Model):
    model_load: ModelLoadConfig = ModelLoadConfig()
    training: TrainingConfig = TrainingConfig()
    inference: InferenceConfig = InferenceConfig()
    telemetry: TelemetryConfig = TelemetryConfig()
    network_log: NetworkLogConfig = NetworkLogConfig()


class Config(_Model):
    app: AppConfig = AppConfig()
    camera: CameraConfig = CameraConfig()
    segments: SegmentsConfig = SegmentsConfig()


def find_config(explicit: Path | None = None) -> Path | None:
    """Return the settings file to use, or None for the built-in defaults."""
    if explicit is not None:
        return explicit
    user = USER_CONFIG.expanduser()
    if user.is_file():
        return user
    repo = REPO_ROOT / "config.toml"
    # The second check makes sure this is our repo and not a parent of site-packages.
    if repo.is_file() and (REPO_ROOT / "pyproject.toml").is_file():
        return repo
    return None


def load_config(explicit: Path | None = None) -> Config:
    """Load the settings; every problem is raised as ConfigError."""
    path = find_config(explicit)
    if path is None:
        return Config()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ConfigError(f"{path}: cannot read the file: {error.strerror}") from error
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path}: not valid TOML: {error}") from error
    try:
        return Config.model_validate(data)
    except ValidationError as error:
        problems = [f"  {_key(item['loc'])}: {_reason(item)}" for item in error.errors()]
        raise ConfigError("\n".join([f"{path}: invalid settings", *problems])) from error


def _key(loc: tuple[int | str, ...]) -> str:
    key = ""
    for part in loc:
        key += f"[{part}]" if isinstance(part, int) else f".{part}" if key else part
    return key


def _reason(item: Any) -> str:
    if item["type"] == "extra_forbidden":
        return "unknown key"
    reason = item["msg"].removeprefix("Value error, ")
    if item["type"] == "value_error":
        return reason
    return f"{reason} (got {item['input']!r})"
