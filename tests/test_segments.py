"""The real segments, through the scheduler and the shipped registry."""

import pytest

from neuro.core.config import Config
from neuro.core.scheduler import Scheduler
from neuro.segments import SEGMENTS

SOURCES = {
    "model_load": "loader",
    "training": "train",
    "inference": "infer",
    "telemetry": "telemetry",
    "network_log": "cluster",
}
MAIN = ("model_load", "training", "inference")


def sources(options):
    segments = {name: {"duration": "20s"} for name in MAIN}
    for name, changes in options.items():
        segments.setdefault(name, {}).update(changes)
    config = Config.model_validate({"app": {"seed": 1}, "segments": segments})
    scheduler = Scheduler(config, SEGMENTS)
    events = [event for _ in range(600) for event in scheduler.tick(0.1)]
    return {event.source for event in events if hasattr(event, "source")}


def test_registry_and_config_have_the_same_names():
    assert set(SEGMENTS) == set(dict(Config().segments)) == set(SOURCES)


@pytest.mark.parametrize("name", SOURCES)
def test_each_segment_can_be_disabled(name):
    assert SOURCES[name] in sources({})
    assert SOURCES[name] not in sources({name: {"enabled": False}})


@pytest.mark.parametrize("name", MAIN)
def test_duration_of_each_main_segment(name):
    config = Config.model_validate(
        {"app": {"sequence": [name]}, "segments": {name: {"duration": "3s", "speed": 2.0}}}
    )
    scheduler = Scheduler(config, SEGMENTS)
    scheduler.tick(2.9)
    assert scheduler.run == 0
    scheduler.tick(0.2)
    assert scheduler.run == 1
