import re

import pytest
from helpers import logs, make, play

from neuro.core.config import NetworkLogConfig
from neuro.segments.network_log import NetworkLog


def run(seconds=600, seed=1, **options):
    return play(make(NetworkLog, NetworkLogConfig(**options), seed), seconds)


def test_deterministic():
    assert run(60) == run(60)
    assert run(60) != run(60, seed=2)


def test_only_private_addresses():
    text = "\n".join(log.text for log in logs(run(nodes=1000)))
    addresses = re.findall(r"\d+\.\d+\.\d+\.\d+", text)
    assert len(addresses) > 100
    for address in addresses:
        first, *rest = map(int, address.split("."))
        assert first == 10
        assert all(0 <= part <= 255 for part in rest)


@pytest.mark.parametrize("rate", [1.0, 3.0, 20.0])
def test_rate_option(rate):
    assert len(run(lines_per_second=rate)) == pytest.approx(600 * rate, rel=0.1)


def test_rhythm_has_bursts_and_pauses():
    segment = make(NetworkLog, NetworkLogConfig(lines_per_second=3.0))
    per_second = [len(play(segment, 1)) for _ in range(300)]
    assert max(per_second) >= 7
    assert per_second.count(0) >= 15


def test_nodes_option():
    text = "\n".join(log.text for log in logs(run(nodes=4)))
    assert {int(n) for n in re.findall(r"node-(\d+)", text)} == {0, 1, 2, 3}


def test_incidents_recover():
    assert {log.level for log in logs(run(incident_chance=0))} == {"debug", "info", "ok"}
    events = logs(run(incident_chance=1))
    assert events[0].level in ("warn", "error")
    assert sum(log.level == "ok" for log in events) >= len(events) / 5


def test_lines_do_not_repeat_soon():
    lines = [log.text for log in logs(run(300))]
    assert len(set(lines)) > 0.98 * len(lines)
