"""Colors of the `matrix` theme, for the stylesheet and for text built in code."""

from textual.theme import Theme

BACKGROUND = "#050a07"
PANEL = "#0a130d"
BORDER = "#1c4a2c"
TEXT = "#a9d8b6"
MUTED = "#4f7a5c"
GREEN = "#35e06f"
CYAN = "#41d6c3"
AMBER = "#e8b84a"
RED = "#ff5f56"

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
    variables={"line": BORDER, "muted": MUTED},
)
