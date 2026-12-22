"""Shared by the segment tests."""

import random

from neuro.core.events import Log, Metric, Progress


def play(segment, seconds, dt=1 / 15):
    """Tick a segment like the UI does and return all events."""
    events = []
    for _ in range(round(seconds / dt)):
        events += segment.tick(dt)
    return events


def make(segment_class, cfg, seed=1):
    return segment_class(cfg, random.Random(seed))


def logs(events):
    return [event for event in events if isinstance(event, Log)]


def values(events, name):
    return [e.value for e in events if isinstance(e, Metric) and e.name == name]


def fractions(events):
    return [event.fraction for event in events if isinstance(event, Progress)]
