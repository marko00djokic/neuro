"""Widgets that show events."""

from collections.abc import Iterable
from datetime import datetime

from rich.text import Text
from textual.widgets import RichLog, Static

from neuro.core.events import Log
from neuro.ui.theme import GREEN, LEVEL_COLORS, MUTED, TEXT


def clock(seconds: float) -> str:
    """Format seconds as 04:05 or 1:04:05."""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes:02}:{secs:02}"


class StatusBar(Static):
    """Top line: title, current segment, elapsed and remaining time."""

    def __init__(self) -> None:
        super().__init__(id="status")
        self._shown = ""

    def show(self, segment: str | None, elapsed: float, remaining: float | None) -> None:
        left = "no auto-stop" if remaining is None else f"stops in {clock(remaining + 0.999)}"
        text = f"{segment or 'idle'}\n{clock(elapsed)}\n{left}"
        if text == self._shown:
            return
        self._shown = text
        self.update(
            Text.assemble(
                (" NEURO ", f"bold reverse {GREEN}"),
                (f"  {segment or 'idle'}", f"bold {TEXT}"),
                ("   up ", MUTED),
                (clock(elapsed), TEXT),
                (f"   {left}", MUTED),
                no_wrap=True,
                overflow="ellipsis",
            )
        )


class LogPanel(RichLog):
    """Scrolling log. Lines are Text objects, so brackets are never read as markup."""

    can_focus = False

    def __init__(self, max_lines: int) -> None:
        super().__init__(id="log", max_lines=max_lines, wrap=False, markup=False, highlight=False)
        self.border_title = "log"

    def add(self, logs: Iterable[Log]) -> None:
        lines = [self._line(log) for log in logs]
        if lines:
            self.write(Text("\n").join(lines))

    @staticmethod
    def _line(log: Log) -> Text:
        color = LEVEL_COLORS[log.level]
        return Text.assemble(
            (f"{datetime.now():%H:%M:%S} ", MUTED),
            (f"{log.level.upper():<5} ", f"bold {color}"),
            (f"{log.source:<10} ", MUTED),
            (log.text, color if log.level in ("warn", "error") else TEXT),
        )
