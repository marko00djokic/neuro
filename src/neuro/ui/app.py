"""The Textual app: owns the clock, routes events to panels, handles every exit."""

import asyncio
import signal
from time import monotonic
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Input

from neuro.core.config import Config
from neuro.core.countdown import Countdown
from neuro.core.events import Event, Log
from neuro.core.scheduler import Scheduler
from neuro.segments import SEGMENTS
from neuro.ui.panels import LogPanel, StatusBar
from neuro.ui.stop_dialog import StopDialog
from neuro.ui.theme import MATRIX

# After a pause such as a suspended laptop, do not replay all of the missed time.
_LONGEST_STEP = 1.0

_COMMANDS = {
    "help": "list the commands",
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

    def __init__(self, config: Config) -> None:
        super().__init__()
        # Before mounting, because the stylesheet uses variables of the theme.
        self.register_theme(MATRIX)
        self.theme = config.app.theme
        self._settings = config.app
        self._scheduler = Scheduler(config, SEGMENTS)
        self._countdown = Countdown(config.app.duration)
        self._last_tick = 0.0

    def compose(self) -> ComposeResult:
        yield StatusBar()
        yield LogPanel(self._settings.log_lines)
        yield Input(placeholder="type help or stop", id="command")

    def on_mount(self) -> None:
        self.query_one("#command").focus()
        # Panels are kept because a query from the app searches the dialog while it is open.
        self._status = self.query_one(StatusBar)
        self._log_panel = self.query_one(LogPanel)
        loop = asyncio.get_running_loop()
        for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            loop.add_signal_handler(number, self._leave)
        self._last_tick = monotonic()
        self.set_interval(1 / self._settings.log_fps, self._tick)

    def _tick(self) -> None:
        now = monotonic()
        dt, self._last_tick = now - self._last_tick, now
        self._countdown.tick(dt)
        if self._countdown.expired:
            self._leave()
            return
        self._show(self._scheduler.tick(min(dt, _LONGEST_STEP)))
        self._status.show(
            self._scheduler.current, self._countdown.elapsed, self._countdown.remaining
        )

    def _show(self, events: list[Event]) -> None:
        self._log_panel.add(event for event in events if isinstance(event, Log))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.clear()
        match text.lower():
            case "":
                pass
            case "stop":
                self.action_ask_stop()
            case "help":
                self._reply(*(f"{name:<6}{about}" for name, about in _COMMANDS.items()))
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
