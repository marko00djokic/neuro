"""The Textual app: owns the clock, routes events to panels, handles every exit."""

import asyncio
import signal
from collections.abc import Mapping
from time import monotonic
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.events import Resize
from textual.widgets import Input

from neuro.capture.camera import Camera, State
from neuro.core.config import Config
from neuro.core.countdown import Countdown
from neuro.core.events import Event, Grid, Log, Metric, Progress, Token
from neuro.core.scheduler import Scheduler
from neuro.segments import SEGMENTS
from neuro.segments.base import Segment
from neuro.ui.panels import Chart, Heatmap, LogPanel, ProgressLine, StatusBar, Stream, Tiles, clock
from neuro.ui.stop_dialog import StopDialog
from neuro.ui.theme import PALETTES
from neuro.ui.views import EMPTY, TELEMETRY_CHART, TELEMETRY_TILES, VIEWS

# After a pause such as a suspended laptop, do not replay all of the missed time.
_LONGEST_STEP = 1.0

# Smallest terminal that shows the right column.
_FULL_WIDTH, _FULL_HEIGHT = 120, 35

_COMMANDS = {
    "help": "list the commands",
    "camera": "record the camera to a file",
    "camera stop": "finish the recording",
    "stop": "leave neuro, after a confirmation (also Ctrl+C, Ctrl+Q)",
}


class NeuroApp(App[None]):
    """Full-screen simulation."""

    TITLE = "neuro"
    CSS_PATH = "neuro.tcss"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS: ClassVar = [
        # Textual quits on Ctrl+Q by itself; priority also beats the focused input.
        Binding("ctrl+c,ctrl+q", "ask_stop", "Stop", priority=True, show=False),
    ]

    def __init__(
        self,
        config: Config,
        registry: Mapping[str, type[Segment]] = SEGMENTS,
        camera: Camera | None = None,
    ) -> None:
        super().__init__()
        # Before mounting, because the stylesheet uses variables of the theme.
        palette = PALETTES[config.app.theme]
        self.register_theme(palette.theme())
        self.theme = palette.name
        self._settings = config.app
        self._scheduler = Scheduler(config, registry)
        self._countdown = Countdown(config.app.duration)
        # Whoever runs the app closes the camera afterwards, so that the UI never waits for it.
        self._camera = camera or Camera(config.camera)
        self._autostart_camera = config.camera.autostart
        self._last_tick = 0.0
        self._run: int | None = None

        # Kept as attributes: a query from the app would search the dialog while it is open,
        # and the first resize arrives before anything is mounted.
        self._status = StatusBar(palette)
        self._log_panel = LogPanel(palette, config.app.log_lines)
        self._stream = Stream(palette)
        self._tiles = Tiles(palette)
        self._main_chart = Chart(palette, config.app.chart_points, id="main-chart")
        self._telemetry_chart = Chart(palette, config.app.chart_points, id="telemetry-chart")
        self._heatmap = Heatmap(palette)
        self._side = Vertical(id="side")
        self._progress = ProgressLine(palette)

    def compose(self) -> ComposeResult:
        yield self._status
        with Horizontal(id="body"):
            with Vertical(id="main"):
                yield self._log_panel
                yield self._stream
            with self._side:
                yield self._tiles
                yield self._main_chart
                yield self._telemetry_chart
                yield self._heatmap
        yield self._progress
        yield Input(placeholder="type help or stop", id="command")

    def on_mount(self) -> None:
        self.query_one("#command").focus()
        self._telemetry_chart.use(TELEMETRY_CHART)
        loop = asyncio.get_running_loop()
        for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            loop.add_signal_handler(number, self._leave)
        if self._autostart_camera:
            self._log_panel.add(self._camera.start())
        self._last_tick = monotonic()
        self.set_interval(1 / self._settings.log_fps, self._tick)
        self.set_interval(1 / self._settings.chart_fps, self._draw_charts)

    def on_resize(self, event: Resize) -> None:
        self._side.display = event.size.width >= _FULL_WIDTH and event.size.height >= _FULL_HEIGHT

    def _tick(self) -> None:
        now = monotonic()
        dt, self._last_tick = now - self._last_tick, now
        self._countdown.tick(dt)
        if self._countdown.expired:
            self._leave()
            return
        events = self._scheduler.tick(min(dt, _LONGEST_STEP))
        if self._run != self._scheduler.run:
            self._run = self._scheduler.run
            self._switch_view(self._scheduler.current)
        self._show(events)
        self._log_panel.add(self._camera.poll())
        self._status.show(
            self._scheduler.current,
            self._countdown.elapsed,
            self._countdown.remaining,
            self._camera_label(),
        )

    def _camera_label(self) -> str:
        """Text of the indicator; empty only when the camera is off."""
        match self._camera.state:
            case State.OFF:
                return ""
            case State.RECORDING:
                return f"REC {clock(self._camera.seconds)}"
            case state:
                return f"CAMERA {state.value}"

    def _show(self, events: list[Event]) -> None:
        self._log_panel.add(event for event in events if isinstance(event, Log))
        for event in events:
            match event:
                case Metric():
                    self._tiles.add(event)
                    self._main_chart.add(event)
                    self._telemetry_chart.add(event)
                case Progress():
                    self._progress.show(event)
                case Grid():
                    self._heatmap.show(event)
        self._stream.add(event.text for event in events if isinstance(event, Token))

    def _switch_view(self, segment: str | None) -> None:
        view = VIEWS.get(segment or "", EMPTY)
        self._tiles.use(TELEMETRY_TILES, view.tiles)
        self._main_chart.use(view.chart)
        self._heatmap.use(view.grid, view.grid_title)
        self._stream.clear()
        self._stream.display = view.stream
        self._progress.clear()

    def _draw_charts(self) -> None:
        if self._side.display:
            self._tiles.draw()
            self._main_chart.draw()
            self._telemetry_chart.draw()
            self._heatmap.draw()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.clear()
        match " ".join(text.lower().split()):
            case "":
                pass
            case "stop":
                self.action_ask_stop()
            case "camera":
                self._log_panel.add(self._camera.start())
            case "camera stop":
                self._log_panel.add(self._camera.stop())
            case "help":
                self._reply(*(f"{name:<13}{about}" for name, about in _COMMANDS.items()))
            case _:
                self._reply(f"unknown command: {text}", level="warn")

    def _reply(self, *lines: str, level: str = "info") -> None:
        self._log_panel.add(Log("neuro", level, line) for line in lines)

    def action_ask_stop(self) -> None:
        # The key bindings stay active under the dialog; never stack a second one.
        if not isinstance(self.screen, StopDialog):
            self.push_screen(StopDialog(), self._on_answer)

    def _on_answer(self, stop: bool | None) -> None:
        if stop:
            self._leave()

    def _leave(self) -> None:
        self.exit(return_code=0)
