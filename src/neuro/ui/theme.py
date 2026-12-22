"""Colors of the `matrix` theme, for the stylesheet and for text built in code."""

from textual.theme import Theme

BACKGROUND = "#050a07"
PANEL = "#0a130d"
LINE = "#1c4a2c"
TEXT = "#a9d8b6"
MUTED = "#4f7a5c"
GREEN = "#35e06f"
CYAN = "#41d6c3"
AMBER = "#e8b84a"
RED = "#ff5f56"

# Heatmap colors from 0.0 to 1.0.
HEAT = ("#07100a", "#0d3a20", "#16844a", "#35e06f", "#d8ffe2")

LEVEL_COLORS = {"debug": MUTED, "info": CYAN, "ok": GREEN, "warn": AMBER, "error": RED}

MATRIX = Theme(
    name="matrix",
    primary=GREEN,
    secondary=CYAN,
    accent=GREEN,
    foreground=TEXT,
    background=BACKGROUND,
    surface=PANEL,
    panel=PANEL,
    success=GREEN,
    warning=AMBER,
    error=RED,
    dark=True,
    variables={"line": LINE, "muted": MUTED},
)
