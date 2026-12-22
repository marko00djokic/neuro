"""What every segment has in common."""

import random
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import ClassVar, Literal

from neuro.core.config import MainSegmentConfig, SegmentConfig
from neuro.core.events import Event


class Segment(ABC):
    """A simulation that turns elapsed time into events."""

    name: ClassVar[str]  # equals the config block name
    lane: ClassVar[Literal["main", "background"]]

    def __init__(self, cfg: SegmentConfig, rng: random.Random) -> None:
        self.cfg = cfg
        self.rng = rng
        self._last_pick = -1

    def pick[T](self, options: Sequence[T]) -> T:
        """Choose one of the options, never the same position twice in a row."""
        index = self.rng.randrange(len(options))
        if index == self._last_pick:
            index = (index + self.rng.randrange(1, len(options))) % len(options)
        self._last_pick = index
        return options[index]

    @abstractmethod
    def tick(self, dt: float) -> list[Event]:
        """Advance by `dt` seconds, already multiplied by the configured speed."""


class MainSegment(Segment):
    """A segment with an end; knows how much of it has passed."""

    lane = "main"

    def __init__(self, cfg: MainSegmentConfig, rng: random.Random) -> None:
        super().__init__(cfg, rng)
        # `dt` arrives multiplied by speed, so the length has to be as well.
        self.length = cfg.duration * cfg.speed
        self.elapsed = 0.0

    def tick(self, dt: float) -> list[Event]:
        self.elapsed += dt
        return self.play(dt)

    @abstractmethod
    def play(self, dt: float) -> list[Event]:
        """Same as `tick`, called after `elapsed` has been updated."""

    @property
    def fraction(self) -> float:
        """Share of the segment that has passed; exactly 1.0 on its last tick."""
        fraction = self.elapsed / self.length
        return 1.0 if fraction > 1 - 1e-6 else fraction


class Pulse:
    """Fires at an uneven rhythm: about every `interval` seconds, give or take `jitter`."""

    def __init__(self, rng: random.Random, interval: float, jitter: float = 0.0) -> None:
        self._rng = rng
        self.interval = interval
        self.jitter = jitter
        self._left = self._pause()

    def tick(self, dt: float) -> int:
        """Return how many times it fired during `dt`."""
        fired = 0
        self._left -= dt
        while self._left <= 0:
            fired += 1
            self._left += self._pause()
        return fired

    def _pause(self) -> float:
        return self.interval * (1 + self._rng.uniform(-self.jitter, self.jitter))


class Rhythm:
    """Uneven log rhythm: bursts of lines, then a pause; `rate` lines per second on average."""

    def __init__(self, rng: random.Random, rate: float, longest_burst: int = 8) -> None:
        self._rng = rng
        self._interval = 1 / rate
        self._longest_burst = longest_burst
        self._gaps: list[float] = []
        self._left = self._interval * rng.random()

    def tick(self, dt: float) -> int:
        """Return how many lines are due after `dt` more seconds."""
        due = 0
        self._left -= dt
        while self._left <= 0:
            due += 1
            if not self._gaps:
                self._plan_burst()
            self._left += self._gaps.pop()
        return due

    def _plan_burst(self) -> None:
        lines = self._rng.randint(1, self._longest_burst)
        total = lines * self._interval * self._rng.uniform(0.6, 1.4)
        short = self._interval * 0.2
        # Popped from the end, so the long pause comes after the burst.
        self._gaps = [total - short * (lines - 1)] + [short] * (lines - 1)
