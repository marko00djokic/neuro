from itertools import pairwise
from statistics import correlation

import pytest
from helpers import logs, make, play, values

from neuro.core.config import TelemetryConfig
from neuro.segments.telemetry import Telemetry


def run(seconds=900, seed=1, **options):
    return play(make(Telemetry, TelemetryConfig(**options), seed), seconds)


def test_deterministic():
    assert run(60) == run(60)
    assert run(60) != run(60, seed=2)


def test_ranges_follow_the_options():
    events = run(vram_gb=24.0, max_power=300.0, max_temp=70.0)
    limits = {"gpu.load": (0, 100), "gpu.vram": (5, 24), "gpu.temp": (27, 70)}
    for name, (low, high) in {**limits, "gpu.power": (0.13 * 300, 300)}.items():
        assert all(low <= value <= high for value in values(events, name)), name


def test_values_drift_instead_of_jumping():
    events = run()
    for name, most in {"gpu.load": 15, "gpu.vram": 1, "gpu.temp": 2.5, "gpu.power": 80}.items():
        series = values(events, name)
        assert max(abs(a - b) for a, b in pairwise(series)) < most, name
        assert max(series) - min(series) > most / 5, name


def test_heat_follows_load_with_a_delay():
    events = run(3600)
    load, power, temp = (values(events, f"gpu.{name}") for name in ("load", "power", "temp"))
    assert correlation(load, power) > 0.95
    lag = 16  # samples, 8 seconds
    assert correlation(load[:-lag], temp[lag:]) > correlation(load, temp) + 0.1


def test_rates():
    events = run(600, samples_per_second=5.0, report_every=2.0)
    assert len(values(events, "gpu.load")) == pytest.approx(3000, abs=2)
    assert len(logs(events)) == pytest.approx(300, rel=0.15)
