from itertools import pairwise

from helpers import make

from neuro.core.config import TelemetryConfig
from neuro.segments.telemetry import Telemetry


def test_pick_never_repeats_a_position():
    segment = make(Telemetry, TelemetryConfig())
    picks = [segment.pick("abcd") for _ in range(500)]
    assert set(picks) == set("abcd")
    assert all(first != second for first, second in pairwise(picks))
