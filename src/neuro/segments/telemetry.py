"""Simulated accelerator sensors. Reads nothing from the real machine."""

import math
import random
from typing import ClassVar

from neuro.core.config import TelemetryConfig
from neuro.core.events import Event, Log, Metric
from neuro.segments.base import Pulse, Segment

_AMBIENT = 27.0  # °C
_IDLE_POWER = 0.13  # share of the maximum
_POWER_LAG = 0.8  # seconds
_HEAT_LAG = 14.0  # seconds; heat follows power slowly
_LOAD_LAG = 2.5  # seconds


class Telemetry(Segment):
    """Load drives power, and power drives temperature with a delay."""

    name = "telemetry"
    lane = "background"
    cfg: TelemetryConfig

    _MOODS: ClassVar = ((94.0, 8), (86.0, 4), (72.0, 2), (38.0, 1))  # target load, weight

    def __init__(self, cfg: TelemetryConfig, rng: random.Random) -> None:
        super().__init__(cfg, rng)
        self._step = 1 / cfg.samples_per_second
        self._sample = Pulse(rng, self._step)
        self._mood = Pulse(rng, 9.0, jitter=0.7)
        self._report = Pulse(rng, cfg.report_every, jitter=0.4)
        self._target = 90.0
        self._load = 20.0
        self._power = self._wanted_power()
        self._temp = 41.0
        self._vram = 0.55

    def tick(self, dt: float) -> list[Event]:
        events: list[Event] = []
        if self._mood.tick(dt):
            targets, weights = zip(*self._MOODS, strict=True)
            self._target = self.rng.choices(targets, weights)[0]
        for _ in range(self._sample.tick(dt)):
            self._advance()
            events += [
                Metric("gpu.load", self._load, "%"),
                Metric("gpu.vram", self._vram * self.cfg.vram_gb, "GB"),
                Metric("gpu.temp", self._temp, "°C"),
                Metric("gpu.power", self._power, "W"),
            ]
        events += [self._status() for _ in range(self._report.tick(dt))]
        return events

    def _advance(self) -> None:
        noise = self.rng.gauss(0, 2.2) * math.sqrt(min(1.0, self._step))
        self._load += (self._target - self._load) * self._share(_LOAD_LAG) + noise
        self._load = min(100.0, max(0.0, self._load))
        self._power += (self._wanted_power() - self._power) * self._share(_POWER_LAG)
        hot = _AMBIENT + (self.cfg.max_temp - _AMBIENT) * self._power / self.cfg.max_power
        self._temp += (hot - self._temp) * self._share(_HEAT_LAG)
        wanted_vram = 0.62 + 0.3 * self._load / 100
        self._vram += (wanted_vram - self._vram) * self._share(20.0)

    def _wanted_power(self) -> float:
        return self.cfg.max_power * (_IDLE_POWER + (1 - _IDLE_POWER) * self._load / 100)

    def _share(self, lag: float) -> float:
        """How much of the distance to a target is covered in one step."""
        return 1 - math.exp(-self._step / lag)

    def _status(self) -> Log:
        r = self.rng
        device = f"gpu{r.randrange(8)}"
        clock = 1100 + 8.8 * self._load + r.uniform(-15, 15)
        if self._temp > self.cfg.max_temp - 8:
            return Log(
                "telemetry",
                "warn",
                f"{device} {self._temp:.0f}°C near limit {self.cfg.max_temp:.0f}°C, fan raised",
            )
        text = self.pick(
            (
                f"{device} {self._load:.0f}% {self._power:.0f}W {self._temp:.0f}°C "
                f"sm={clock:.0f}MHz mem=2619MHz",
                f"{device} ecc corrected={r.randrange(3)} uncorrected=0 retired_pages=0",
                f"{device} nvlink tx={r.uniform(90, 210):.0f}GB/s rx={r.uniform(90, 210):.0f}GB/s",
                f"{device} pcie gen5 x16 replay=0 throttle=none fan={35 + self._temp * 0.6:.0f}%",
            )
        )
        return Log("telemetry", "debug", text)
