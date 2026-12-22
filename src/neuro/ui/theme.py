"""Colors of the `matrix` theme, for the stylesheet and for text built in code."""

from textual.theme import Theme

BACKGROUND = "#050a07"
PANEL = "#0a130d"
LINE = "#1c4a2c"
TEXT = "#a9d8b6"
DIM = "#7ba788"
MUTED = "#4f7a5c"
GREEN = "#35e06f"
CYAN = "#41d6c3"
AMBER = "#e8b84a"
RED = "#ff5f56"

# Heatmap colors from 0.0 to 1.0.
HEAT = ("#07100a", "#0d3a20", "#16844a", "#35e06f", "#d8ffe2")

# Color of the level name and of the message.
LEVEL_COLORS = {
    "debug": (MUTED, DIM),
    "info": (CYAN, TEXT),
    "ok": (GREEN, TEXT),
    "warn": (AMBER, AMBER),
    "error": (RED, RED),
}
LEVEL_NAMES = {"debug": "DBG", "info": "INF", "ok": "OK", "warn": "WRN", "error": "ERR"}

MATRIX = Theme(
    name="matrix",
    primary=GREEN,
    secondary=CYAN,
    accent=GREEN,
    foreground=TEXT,
    background=BACKGROUND,
    surface=BACKGROUND,
    panel=PANEL,
    success=GREEN,
    warning=AMBER,
    error=RED,
    dark=True,
    variables={"line": LINE, "muted": MUTED},
)
