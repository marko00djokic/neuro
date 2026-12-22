from itertools import pairwise
from statistics import mean

import pytest
from helpers import fractions, logs, make, play, values

from neuro.core.config import TrainingConfig
from neuro.core.events import Grid
from neuro.segments.training import Training


def run(seconds=90, seed=1, **options):
    cfg = TrainingConfig(duration=f"{seconds}s", **options)
    return play(make(Training, cfg, seed), seconds * cfg.speed)


def text(events):
    return "\n".join(log.text for log in logs(events))


def test_deterministic():
    assert run() == run()
    assert run() != run(seed=2)


@pytest.mark.parametrize("seconds", [1, 20, 90])
def test_ends_at_the_last_step(seconds):
    events = run(seconds)
    assert fractions(events)[-1] == 1.0
    assert values(events, "train.step") == list(range(1, 4 * seconds + 1))


def test_loss_falls_with_noise():
    loss = values(run(spike_chance=0), "train.loss")
    assert loss[0] == pytest.approx(10.8, rel=0.1)
    assert mean(loss[-20:]) == pytest.approx(1.9, rel=0.05)
    averages = [mean(loss[i : i + 60]) for i in range(0, 360, 60)]
    assert averages == sorted(averages, reverse=True)
    assert any(later > earlier for earlier, later in pairwise(loss))


def test_spikes_are_rare_and_recover():
    assert "spike" not in text(run(spike_chance=0))
    events = run(600, spike_chance=0.01)
    assert 10 <= text(events).count("spike") <= 45
    assert mean(values(events, "train.loss")[-100:]) < 2.6


def test_learning_rate_warms_up_and_decays():
    rate = values(run(learning_rate=1e-3, warmup=0.1), "train.lr")
    peak = rate.index(max(rate))
    assert peak == 35
    assert max(rate) == pytest.approx(1e-3)
    assert rate[:peak] == sorted(rate[:peak])
    assert rate[peak:] == sorted(rate[peak:], reverse=True)
    assert rate[-1] == pytest.approx(1e-4)


def test_ranges():
    events = run(300, spike_chance=0.2)
    assert all(value > 0 for value in values(events, "train.loss"))
    assert all(0 < value < 10 for value in values(events, "train.grad_norm"))
    grids = [event for event in events if isinstance(event, Grid)]
    assert all(0 <= cell <= 1 for grid in grids for row in grid.rows for cell in row)


def test_options():
    events = run(steps_per_second=10.0, layers=5, eval_every=100, checkpoint_every=300)
    assert len(values(events, "train.loss")) == 900
    assert text(events).count("eval step") == 9
    assert text(events).count("checkpoint step") == 3
    assert {len(event.rows) for event in events if isinstance(event, Grid)} == {5}
    few, many = (len(logs(run(lines_per_second=rate))) for rate in (1.0, 10.0))
    assert many > few + 500


def test_a_step_is_logged_once():
    lines = [log.text for log in logs(run(lines_per_second=20)) if log.text.startswith("step")]
    assert len(lines) > 100
    assert len({line.split()[1] for line in lines}) == len(lines)


def test_no_warmup():
    assert max(values(run(warmup=0), "train.lr")) == pytest.approx(3e-4, rel=0.01)
