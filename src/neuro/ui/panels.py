"""Widgets that show events."""

from collections import deque
from collections.abc import Iterable
from datetime import datetime
from functools import lru_cache
from itertools import groupby
from textwrap import wrap

from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual.color import Color, Gradient
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Static
from textual_plotext import PlotextPlot

from neuro.core.events import Grid, Log, Metric, Progress
from neuro.ui.theme import LEVEL_NAMES, Palette
from neuro.ui.views import ChartSpec, Tile


def clock(seconds: float) -> str:
    """Format seconds as 04:05 or 1:04:05."""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes:02}:{secs:02}"


class StatusBar(Static):
    """Top line: title, current segment, elapsed and remaining time."""

    def __init__(self, palette: Palette) -> None:
        super().__init__(id="status")
        self._palette = palette
        self._shown = ""

    def show(
        self, segment: str | None, elapsed: float, remaining: float | None, camera: str = ""
    ) -> None:
        left = "no auto-stop" if remaining is None else f"stops in {clock(remaining + 0.999)}"
        text = f"{segment or 'idle'}\n{clock(elapsed)}\n{left}\n{camera}"
        if text == self._shown:
            return
        self._shown = text
        self.update(
            Text.assemble(
                (" NEURO ", f"bold reverse {self._palette.primary}"),
                # Camera indicator, temporarily off; uncomment to show it again.
                # First, so that a narrow terminal never cuts it off.
                # (f" ● {camera} " if camera else "", f"bold reverse {self._palette.error}"),
                (f"  {segment or 'idle'}", f"bold {self._palette.text}"),
                ("   up ", self._palette.muted),
                (clock(elapsed), self._palette.text),
                (f"   {left}", self._palette.muted),
                no_wrap=True,
                overflow="ellipsis",
            ),
            layout=False,
        )


class LogPanel(Widget):
    """Shows the newest log lines, cut to the width of the panel.

    Not a RichLog: that one lays out the whole screen again on every write, which cost
    more CPU than everything else together.
    """

    def __init__(self, palette: Palette, max_lines: int) -> None:
        super().__init__(id="log")
        self._palette = palette
        self.border_title = "log"
        self.lines: deque[Strip] = deque(maxlen=max_lines)

    def add(self, logs: Iterable[Log]) -> None:
        # Text objects, not markup, so brackets in a message are shown as they are.
        lines = [Strip(self._line(log).render(self.app.console)) for log in logs]
        if lines:
            self.lines.extend(lines)
            self.refresh()

    def render_line(self, y: int) -> Strip:
        width, height = self.content_size
        index = len(self.lines) - min(len(self.lines), height) + y
        if y >= height or index >= len(self.lines):
            return Strip.blank(width, self.rich_style)
        # Strips cache both results, so a line is only built once per width.
        return self.lines[index].crop_extend(0, width, None).apply_style(self.rich_style)

    def _line(self, log: Log) -> Text:
        level_color, text_color = self._palette.level(log.level)
        # Kept narrow: at 120 columns the message has about 45 left.
        return Text.assemble(
            (f"{datetime.now():%H:%M:%S} ", self._palette.muted),
            (f"{LEVEL_NAMES[log.level]:<3} ", f"bold {level_color}"),
            (f"{log.source:<9} ", self._palette.muted),
            (log.text, text_color),
        )


class Stream(Widget):
    """Generated text that grows token by token; shows its last lines."""

    _PARAGRAPHS = 12  # more than fits, so old ones can go without a visible change

    def __init__(self, palette: Palette) -> None:
        super().__init__(id="stream")
        self._palette = palette
        self.border_title = "output"
        self._paragraphs = deque([""], maxlen=self._PARAGRAPHS)

    def clear(self) -> None:
        self._paragraphs = deque([""], maxlen=self._PARAGRAPHS)
        self.refresh()

    def add(self, tokens: Iterable[str]) -> None:
        text = "".join(tokens)
        if not text:
            return
        first, *others = text.split("\n")
        self._paragraphs[-1] += first
        self._paragraphs.extend(others)
        self.refresh()

    def render(self) -> Text:
        width, height = self.content_size
        prompt, answer = f"bold {self._palette.secondary}", self._palette.text
        lines: list[Text] = []
        for paragraph in self._paragraphs:
            style = prompt if paragraph.startswith("> ") else answer
            lines += [Text(line, style) for line in wrap(paragraph, max(1, width - 1))]
        if lines:
            lines[-1].append("▌", self._palette.primary)
        return Text("\n").join(lines[-height:] if height else [])


class Tiles(Static):
    """Latest values: one row of tiles that stays and one per main segment."""

    _COLUMNS = 4

    def __init__(self, palette: Palette) -> None:
        super().__init__(id="tiles")
        self._palette = palette
        self.border_title = "metrics"
        self._rows: tuple[tuple[Tile, ...], ...] = ()
        self._values: dict[str, float] = {}

    def use(self, *rows: tuple[Tile, ...]) -> None:
        kept = {tile.metric for tile in rows[0]}
        self._values = {name: value for name, value in self._values.items() if name in kept}
        self._rows = rows

    def add(self, metric: Metric) -> None:
        self._values[metric.name] = metric.value

    def draw(self) -> None:
        width = max(1, self.content_size.width // self._COLUMNS)
        label_style, value_style = self._palette.muted, f"bold {self._palette.primary}"
        lines = []
        for tiles in self._rows:
            labels = "".join(f"{tile.label:<{width}.{width - 1}}" for tile in tiles)
            values = "".join(f"{self._value(tile):<{width}.{width - 1}}" for tile in tiles)
            lines += [Text(labels, label_style), Text(values, value_style), Text()]
        self.update(Text("\n").join(lines[:-1]), layout=False)

    def _value(self, tile: Tile) -> str:
        value = self._values.get(tile.metric)
        return "-" if value is None else tile.format.format(value)


class Chart(PlotextPlot):
    """Line chart of one or more metrics."""

    can_focus = False

    def __init__(self, palette: Palette, points: int, id: str) -> None:
        super().__init__(id=id)
        self._palette = palette
        self._points = points
        self._spec = ChartSpec("")
        self._series: dict[str, deque[float]] = {}
        self._changed = True

    def use(self, spec: ChartSpec) -> None:
        """Start over with other metrics."""
        self._spec = spec
        self._series = {name: deque(maxlen=self._points) for name in spec.lines}
        self._changed = True
        self.border_title = spec.title

    def add(self, metric: Metric) -> None:
        if (series := self._series.get(metric.name)) is not None:
            series.append(metric.value)
            self._changed = True

    def draw(self) -> None:
        if not self._changed:
            return
        self._changed = False
        self.plt.clear_figure()
        self.plt.frame(False)
        self.plt.xticks([])
        self._scale()
        for name, series in self._series.items():
            if len(series) > 1:
                color = Color.parse(getattr(self._palette, self._spec.lines[name])).rgb
                self.plt.plot(list(series), marker="braille", color=color)
        self.refresh()

    def _scale(self) -> None:
        """Three evenly spaced marks; plotext's own ones skip values on small charts."""
        values = [value for series in self._series.values() for value in series]
        low, high = self._spec.limits or (min(values, default=0), max(values, default=0))
        if low == high:
            high = low + 1
        marks = [low, (low + high) / 2, high]
        self.plt.ylim(low, high)
        self.plt.yticks(marks, [f"{mark:>5.{0 if high >= 100 else 1}f} " for mark in marks])


class ProgressLine(Widget):
    """One line: label, bar, percentage."""

    def __init__(self, palette: Palette) -> None:
        super().__init__(id="progress")
        self._palette = palette
        self._progress: Progress | None = None

    def show(self, progress: Progress) -> None:
        if progress != self._progress:
            self._progress = progress
            self.refresh()

    def clear(self) -> None:
        self._progress = None
        self.refresh()

    def render(self) -> Text:
        if self._progress is None:
            return Text()
        label = f"{self._progress.label}  "
        percent = f"  {self._progress.fraction:4.0%}"
        width = max(0, self.content_size.width - len(label) - len(percent))
        done = int(width * self._progress.fraction)
        return Text.assemble(
            (label, self._palette.text),
            ("━" * done, self._palette.primary),
            ("─" * (width - done), self._palette.line),
            (percent, f"bold {self._palette.primary}"),
            no_wrap=True,
            overflow="crop",
        )


class Heatmap(Widget):
    """Grid of values as colored half blocks, stretched to the size of the panel."""

    def __init__(self, palette: Palette) -> None:
        super().__init__(id="heatmap")
        gradient = Gradient.from_colors(*palette.heat)
        self._colors = [gradient.get_color(n / (_LEVELS - 1)).hex for n in range(_LEVELS)]
        self._grid = ""
        self._rows: tuple[tuple[float, ...], ...] = ()
        self._changed = False

    def use(self, grid: str, title: str) -> None:
        """Start over with another grid."""
        self._grid = grid
        self._rows = ()
        self._changed = True
        self.border_title = title

    def show(self, grid: Grid) -> None:
        if grid.name == self._grid:
            self._rows = grid.rows
            self._changed = True

    def draw(self) -> None:
        if self._changed:
            self._changed = False
            self.refresh()

    def render_line(self, y: int) -> Strip:
        width, height = self.content_size
        if not self._rows or not width or y >= height:
            return Strip.blank(width, self.rich_style)
        top = self._row(2 * y, 2 * height, width)
        bottom = self._row(2 * y + 1, 2 * height, width)
        return Strip(
            [
                Segment("▀" * len(list(cells)), _heat_style(*pair))
                for pair, cells in groupby(zip(top, bottom, strict=True))
            ],
            width,
        )

    def _row(self, y: int, height: int, width: int) -> list[str]:
        row = self._rows[y * len(self._rows) // height]
        columns = len(row)
        return [self._colors[_level(row[x * columns // width])] for x in range(width)]


_LEVELS = 16


def _level(value: float) -> int:
    return min(_LEVELS - 1, max(0, int(value * _LEVELS)))


@lru_cache(maxsize=_LEVELS**2)
def _heat_style(upper: str, lower: str) -> Style:
    return Style(color=upper, bgcolor=lower)
