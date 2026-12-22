"""Decides which segments run and collects their events."""

import random
from collections.abc import Mapping
from itertools import count

from neuro.core.config import Config, MainSegmentConfig, SegmentConfig
from neuro.core.events import Event
from neuro.segments.base import Segment

# Leftovers below this are float rounding, not time that still has to be played.
_EPSILON = 1e-9


class Scheduler:
    """Plays main segments one after another and background segments in parallel."""

    def __init__(self, config: Config, registry: Mapping[str, type[Segment]]) -> None:
        self._configs: dict[str, SegmentConfig] = dict(config.segments)
        self._registry = registry
        self._seed = config.app.seed or random.SystemRandom().getrandbits(64)
        self._runs = count()
        self._sequence = [
            name for name in config.app.sequence if name in registry and self._configs[name].enabled
        ]
        self._background = [
            self._create(name)
            for name, segment in registry.items()
            if segment.lane == "background" and self._configs[name].enabled
        ]
        self._position = -1
        self._main: Segment | None = None
        self._left = 0.0
        self._next_main()

    @property
    def current(self) -> str | None:
        """Name of the main segment on screen; None when there is none."""
        return self._main.name if self._main else None

    @property
    def run(self) -> int:
        """Grows by one with every main segment, so the UI can notice a repeat."""
        return self._position

    def tick(self, dt: float) -> list[Event]:
        """Advance everything by `dt` seconds and return what happened."""
        events: list[Event] = []
        for segment in self._background:
            events += segment.tick(dt * segment.cfg.speed)
        while self._main and dt > _EPSILON:
            step = min(dt, self._left)
            events += self._main.tick(step * self._main.cfg.speed)
            dt -= step
            self._left -= step
            if self._left <= _EPSILON:
                self._next_main()
        return events

    def _next_main(self) -> None:
        if not self._sequence:
            return
        self._position += 1
        self._main = self._create(self._sequence[self._position % len(self._sequence)])
        cfg = self._main.cfg
        assert isinstance(cfg, MainSegmentConfig)
        self._left = cfg.duration

    def _create(self, name: str) -> Segment:
        # Each instance has its own generator, so segments cannot disturb each other.
        rng = random.Random(f"{self._seed}/{name}/{next(self._runs)}")
        return self._registry[name](self._configs[name], rng)
