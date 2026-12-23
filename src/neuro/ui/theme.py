"""Colors of every theme, for the stylesheet and for text built in code."""

from dataclasses import dataclass
from typing import Literal

from textual.theme import Theme

# A color by its job, so that data such as `views.py` does not depend on the theme.
Role = Literal["primary", "secondary", "warning"]

LEVEL_NAMES = {"debug": "DBG", "info": "INF", "ok": "OK", "warn": "WRN", "error": "ERR"}


@dataclass(frozen=True)
class Palette:
    name: str
    background: str
    panel: str  # status line and dialog
    line: str  # borders and the empty part of the progress bar
    text: str
    dim: str  # debug messages
    muted: str  # labels, times and log sources
    primary: str
    secondary: str
    warning: str
    error: str
    heat: tuple[str, ...]  # heatmap from 0.0 to 1.0

    def level(self, level: str) -> tuple[str, str]:
        """Color of the level name and of the message."""
        return {
            "debug": (self.muted, self.dim),
            "info": (self.secondary, self.text),
            "ok": (self.primary, self.text),
            "warn": (self.warning, self.warning),
            "error": (self.error, self.error),
        }[level]

    def theme(self) -> Theme:
        """The same colors for Textual."""
        return Theme(
            name=self.name,
            primary=self.primary,
            secondary=self.secondary,
            accent=self.primary,
            foreground=self.text,
            background=self.background,
            surface=self.background,
            panel=self.panel,
            success=self.primary,
            warning=self.warning,
            error=self.error,
            dark=True,
            variables={"line": self.line, "muted": self.muted},
        )


_ALL = (
    Palette(
        name="matrix",
        background="#050a07",
        panel="#0a130d",
        line="#1c4a2c",
        text="#a9d8b6",
        dim="#7ba788",
        muted="#4f7a5c",
        primary="#35e06f",
        secondary="#41d6c3",
        warning="#e8b84a",
        error="#ff5f56",
        heat=("#07100a", "#0d3a20", "#16844a", "#35e06f", "#d8ffe2"),
    ),
    # An old monochrome monitor. Warnings are orange, because amber is the normal color here.
    Palette(
        name="amber",
        background="#0b0703",
        panel="#161007",
        line="#573c12",
        text="#e3c08a",
        dim="#b08f5c",
        muted="#86683a",
        primary="#ffb020",
        secondary="#ffe2a0",
        warning="#ff7d2e",
        error="#ff4f5e",
        heat=("#120b04", "#46290a", "#a3620f", "#ffb020", "#fff3d1"),
    ),
    Palette(
        name="ice",
        background="#060911",
        panel="#0c121e",
        line="#23395c",
        text="#b4cbe6",
        dim="#849dbd",
        muted="#587196",
        primary="#4fb4ff",
        secondary="#b29cff",
        warning="#f0c060",
        error="#ff6474",
        heat=("#080d18", "#12305c", "#2469b8", "#4fb4ff", "#e2f3ff"),
    ),
)

PALETTES = {palette.name: palette for palette in _ALL}
