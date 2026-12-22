import re

import pytest
from helpers import fractions, logs, make, play, values

from neuro.core.config import ModelLoadConfig
from neuro.core.events import Grid
from neuro.segments.model_load import ModelLoad


def run(seconds=45, seed=1, dt=1 / 15, **options):
    cfg = ModelLoadConfig(duration=f"{seconds}s", **options)
    return play(make(ModelLoad, cfg, seed), seconds * cfg.speed, dt)


def test_deterministic():
    assert run() == run()
    assert run() != run(seed=2)


@pytest.mark.parametrize("seconds", [1, 5, 45, 300])
@pytest.mark.parametrize("speed", [0.5, 3.0])
def test_everything_is_loaded_as_the_segment_ends(seconds, speed):
    events = run(seconds, speed=speed)
    progress = fractions(events)
    assert progress == sorted(progress)
    assert progress[-1] == 1.0
    assert progress[-2] < 1.0
    assert logs(events)[-1].text == "helix-70b ready"
    assert values(events, "load.shard")[-1] == 30
    assert values(events, "load.tensors")[-1] == 80 * 9 + 3
    assert sum("verified" in log.text for log in logs(events)) == 30


def test_ranges():
    events = run()
    size = values(events, "load.size")
    assert size == sorted(size)
    assert 60 < size[-1] < 90  # 70B parameters at about one byte
    assert all(0 <= rate < 10 for rate in values(events, "load.rate"))
    grids = [event for event in events if isinstance(event, Grid)]
    assert {len(row) for grid in grids for row in grid.rows} == {48}
    assert all(0 <= cell <= 1 for grid in grids for row in grid.rows for cell in row)
    assert 0 not in grids[-1].rows[0]


def test_options():
    events = run(model="tiny", layers=2, hidden_size=64, shards=3, quantization="q4")
    text = "\n".join(log.text for log in logs(events))
    assert "tiny ready" in text
    assert "shard 003/003 verified" in text
    assert {int(n) for n in re.findall(r"layers\.(\d+)\.", text)} <= {0, 1}
    assert " q4 " in text
    few, many = (len(run(lines_per_second=rate)) for rate in (1.0, 20.0))
    assert many > few + 200


def test_tensors_are_logged_once():
    names = [log.text for log in logs(run(lines_per_second=50)) if "->" in log.text]
    assert len(names) > 300
    assert len(set(names)) == len(names)


def test_one_long_tick():
    events = run(dt=45)
    assert fractions(events) == [1.0]
    assert logs(events)[-1].text == "helix-70b ready"
