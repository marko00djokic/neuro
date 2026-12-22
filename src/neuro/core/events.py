"""What segments tell the UI."""

from dataclasses import dataclass
from typing import Literal

Level = Literal["debug", "info", "ok", "warn", "error"]


@dataclass(frozen=True, slots=True)
class Log:
    """One line for the log panel."""

    source: str
    level: Level
    text: str


@dataclass(frozen=True, slots=True)
class Metric:
    """One point; charts and stat tiles subscribe by name."""

    name: str
    value: float
    unit: str = ""


@dataclass(frozen=True, slots=True)
class Progress:
    """How far a labelled piece of work is, from 0.0 to 1.0."""

    label: str
    fraction: float


@dataclass(frozen=True, slots=True)
class Grid:
    """A whole heatmap: rows of equal length with values from 0.0 to 1.0."""

    name: str
    rows: tuple[tuple[float, ...], ...]


@dataclass(frozen=True, slots=True)
class Token:
    """A piece of generated text; a newline starts a paragraph, "> " marks a prompt."""

    text: str


Event = Log | Metric | Progress | Grid | Token
