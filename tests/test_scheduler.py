import pytest

from neuro.core.config import Config
from neuro.core.events import Log, Metric, Progress
from neuro.core.scheduler import Scheduler
from neuro.segments.base import MainSegment, Pulse, Segment


def main_segment(segment_name):
    class Fake(MainSegment):
        name = segment_name

        def play(self, dt):
            return [
                Log(self.name, "info", f"{self.rng.random()}"),
                Metric(self.name, dt),
                Progress(self.name, self.fraction),
            ]

    return Fake


class FakeTelemetry(Segment):
    name = "telemetry"
    lane = "background"

    def tick(self, dt):
        return [Metric("telemetry", dt), Log("telemetry", "info", f"{self.rng.random()}")]


REGISTRY = {name: main_segment(name) for name in ("model_load", "training", "inference")}
REGISTRY["telemetry"] = FakeTelemetry


def scheduler(app=None, **segments):
    lengths = {"model_load": "1s", "training": "2s", "inference": "3s"}
    blocks = {name: {"duration": length} for name, length in lengths.items()}
    for name, options in segments.items():
        blocks.setdefault(name, {}).update(options)
    config = Config.model_validate({"app": {"seed": 1, **(app or {})}, "segments": blocks})
    return Scheduler(config, REGISTRY)


def played(events, name):
    return sum(e.value for e in events if isinstance(e, Metric) and e.name == name)


def names_per_tick(sched, ticks, dt=0.5):
    names = []
    for _ in range(ticks):
        names.append(sched.current)
        sched.tick(dt)
    return names


def test_order_and_repeat():
    once = ["model_load"] * 2 + ["training"] * 4 + ["inference"] * 6
    assert names_per_tick(scheduler(), 24) == once * 2


def test_sequence_from_config_may_repeat_a_segment():
    sched = scheduler({"sequence": ["inference", "model_load", "model_load"]})
    assert names_per_tick(sched, 5, dt=1) == ["inference"] * 3 + ["model_load"] * 2
    assert sched.run == 3


def test_background_runs_in_parallel():
    sched = scheduler()
    for _ in range(20):
        events = sched.tick(0.5)
        assert played(events, "telemetry") == 0.5
        assert played(events, "model_load") + played(events, "training") + played(
            events, "inference"
        ) == pytest.approx(0.5)


def test_disabled_segments():
    sched = scheduler(training={"enabled": False}, telemetry={"enabled": False})
    assert names_per_tick(sched, 4, dt=1) == ["model_load"] + ["inference"] * 3
    assert played(sched.tick(1), "telemetry") == 0


def test_speed_scales_time_but_not_duration():
    sched = scheduler(model_load={"speed": 3.0}, telemetry={"speed": 0.5})
    events = sched.tick(1)
    assert played(events, "model_load") == 3
    assert played(events, "telemetry") == 0.5
    assert sched.current == "training"


def test_long_tick_crosses_segments():
    events = scheduler().tick(7)
    assert [played(events, name) for name in ("model_load", "training", "inference")] == [2, 2, 3]


@pytest.mark.parametrize("dt", [1 / 15, 0.1, 0.3, 0.7])
@pytest.mark.parametrize("speed", [0.3, 1.0, 7.0])
def test_progress_ends_at_exactly_one(dt, speed):
    sched = scheduler({"sequence": ["training"]}, training={"speed": speed})
    fractions = []
    while sched.run == 0:
        fractions += [e.fraction for e in sched.tick(dt) if isinstance(e, Progress)]
    assert 1.0 in fractions
    assert all(0 <= fraction <= 1 for fraction in fractions)


def test_same_seed_gives_the_same_events():
    def record(seed):
        sched = scheduler({"seed": seed})
        return [sched.tick(0.1) for _ in range(150)]

    assert record(5) == record(5)
    assert record(5) != record(6)
    assert record(0) != record(0)


def test_repeated_segment_is_a_fresh_instance():
    sched = scheduler({"sequence": ["model_load"]})
    first, second = sched.tick(1), sched.tick(1)
    assert [e for e in first if isinstance(e, Progress)] == [Progress("model_load", 1.0)]
    assert [e for e in second if isinstance(e, Progress)] == [Progress("model_load", 1.0)]
    assert first != second


def test_empty_main_sequence():
    off = {"enabled": False}
    for sched in (
        scheduler({"sequence": []}),
        scheduler(model_load=off, training=off, inference=off),
    ):
        assert sched.current is None
        assert played(sched.tick(1), "telemetry") == 1


def test_pulse_keeps_the_average_rhythm():
    import random

    pulse = Pulse(random.Random(1), interval=0.5, jitter=0.8)
    assert sum(pulse.tick(0.07) for _ in range(10_000)) == pytest.approx(1400, rel=0.05)
