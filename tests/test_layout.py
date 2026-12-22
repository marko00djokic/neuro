import math

import pytest

from neuro.core.config import Config
from neuro.core.events import Grid, Log, Metric, Progress
from neuro.segments.base import MainSegment, Segment
from neuro.ui.app import NeuroApp
from neuro.ui.panels import Chart, Heatmap, LogPanel, ProgressLine, Stream, Tiles


class FakeTraining(MainSegment):
    name = "training"

    def play(self, dt):
        wave = tuple(abs(math.sin(self.elapsed + i)) for i in range(12))
        return [
            Log("train", "info", f"step {self.elapsed:.2f}"),
            Metric("train.loss", 3 - self.elapsed / 10),
            Progress("training", self.fraction),
            Grid("train.gradients", (wave, wave[::-1])),
        ]


class FakeTelemetry(Segment):
    name = "telemetry"
    lane = "background"

    def tick(self, dt):
        return [Metric("gpu.load", 80 + self.rng.random()), Metric("gpu.temp", 60)]


def make_app(**training):
    config = {
        "app": {"seed": 1, "duration": "0", "chart_fps": 10},
        "segments": {"training": training},
    }
    registry = {"training": FakeTraining, "telemetry": FakeTelemetry}
    return NeuroApp(Config.model_validate(config), registry)


def text_of(widget):
    return "\n".join(widget.render_line(y).text for y in range(widget.size.height))


def check(app, full):
    log, progress = app.query_one(LogPanel), app.query_one(ProgressLine)
    assert "step" in text_of(log)
    assert "training" in text_of(progress)
    assert app.query_one("#side").display == full
    for widget in (log, progress, app.query_one("#command")):
        assert widget.region.height > 0
        assert app.screen.region.contains_region(widget.region)
    if full:
        assert "2." in text_of(app.query_one(Tiles))
        for chart in app.query(Chart):
            assert any("\u2800" < char <= "\u28ff" for char in text_of(chart))
        assert "▀" in text_of(app.query_one(Heatmap))


@pytest.mark.parametrize(
    ("size", "full"),
    [
        ((80, 24), False),
        ((119, 35), False),
        ((120, 34), False),
        ((120, 35), True),
        ((200, 50), True),
    ],
)
async def test_sizes(size, full):
    app = make_app()
    async with app.run_test(size=size) as pilot:
        await pilot.pause(0.8)
        check(app, full)


async def test_log_follows_the_last_line():
    app = make_app()
    async with app.run_test(size=(120, 35)) as pilot:
        await pilot.pause(3)
        log = app.query_one(LogPanel)
        assert len(log.lines) > log.size.height + 5
        assert log.lines[-1].text.strip() in text_of(log)
        assert log.lines[0].text.strip() not in text_of(log)


async def test_live_resize():
    app = make_app()
    async with app.run_test(size=(120, 35)) as pilot:
        for size in [(80, 24), (200, 50), (10, 3), (1, 1), (120, 35)]:
            await pilot.resize_terminal(*size)
            await pilot.pause(0.3)
            assert app.is_running
        await pilot.pause(0.3)
        check(app, full=True)


async def test_repeated_segment_starts_a_new_chart():
    app = make_app(duration="1s")
    async with app.run_test(size=(120, 35)) as pilot:
        series = app.query_one("#main-chart", Chart)._series
        await pilot.pause(1.4)
        chart = app.query_one("#main-chart", Chart)
        assert chart._series is not series
        assert len(chart._series["train.loss"]) < 12


async def test_no_main_segment():
    app = NeuroApp(Config.model_validate({"app": {"sequence": [], "duration": "0"}}))
    async with app.run_test(size=(120, 35)) as pilot:
        await pilot.pause(0.6)
        assert app.is_running


@pytest.mark.parametrize("size", [(80, 24), (120, 35)])
async def test_output_panel_only_during_inference(size):
    config = {"app": {"seed": 1, "duration": "0", "sequence": ["training", "inference"]}}
    config["segments"] = {"training": {"duration": "1s"}}
    app = NeuroApp(Config.model_validate(config))
    async with app.run_test(size=size) as pilot:
        await pilot.pause(0.4)
        assert not app.query_one(Stream).display
        await pilot.pause(2.5)
        assert app.query_one(Stream).display
        assert "> " in text_of(app.query_one(Stream))
        assert app.query_one(LogPanel).size.height >= 5
