"""Loads the weights of a fictional model. No file is ever opened."""

import random
from bisect import bisect_right
from itertools import accumulate
from typing import NamedTuple

from neuro.core.config import ModelLoadConfig
from neuro.core.events import Event, Grid, Level, Log, Metric, Progress
from neuro.segments.base import MainSegment, Pulse, Rhythm

_BITS = {"q4": 4.5, "q8": 8.5, "fp16": 16.0, "bf16": 16.0}
_VOCABULARY = 128_256
_SAMPLE = 0.25  # seconds between metric points
_DEVICES, _CELLS = 8, 48  # memory map

# Shares of the segment: reading weights happens between these two.
_READ_FROM, _READ_TO = 0.06, 0.9


class Tensor(NamedTuple):
    name: str
    shape: tuple[int, ...]
    gigabytes: float


class ModelLoad(MainSegment):
    name = "model_load"
    cfg: ModelLoadConfig

    def __init__(self, cfg: ModelLoadConfig, rng: random.Random) -> None:
        super().__init__(cfg, rng)
        self._tensors = _tensors(cfg)
        self._ends = list(accumulate(tensor.gigabytes for tensor in self._tensors))
        self._total = self._ends[-1]
        self._sample = Pulse(rng, _SAMPLE)
        self._rhythm = Rhythm(rng, cfg.lines_per_second)
        # Uneven disk speed: how much is read by the end of each equal slice of time.
        speeds = [rng.uniform(0.5, 1.5) for _ in range(40)]
        self._read_by = [0.0, *accumulate(speed / sum(speeds) for speed in speeds)]
        self._read_by[-1] = 1.0
        self._shades = [[rng.uniform(0.25, 0.7) for _ in range(_CELLS)] for _ in range(_DEVICES)]
        self._offsets = [rng.uniform(0.85, 1.0) for _ in range(_DEVICES)]
        self._shard = 0
        self._next_tensor = 0  # so that no tensor is logged twice
        self._last_read = 0.0
        self._since_sample = 0.0
        self._stages = self._plan_stages()

    def play(self, dt: float) -> list[Event]:
        events = self._pass_stages(min(self.fraction, _READ_FROM))
        read = self._read()
        events += self._pass_shards(read)
        lines = self._rhythm.tick(dt)
        if 0 < read < 1:
            events += self._tensor_lines(read, lines)
        events += self._pass_stages(self.fraction)
        self._since_sample += dt
        if self._sample.tick(dt) or self.fraction == 1:
            events += self._measure(read)
        events.append(Progress(f"loading {self.cfg.model}", self.fraction))
        return events

    def _pass_stages(self, until: float) -> list[Event]:
        events: list[Event] = []
        while self._stages and self._stages[0][0] <= until:
            events.append(self._stages.pop(0)[1])
        return events

    def _read(self) -> float:
        """Share of the weights read so far."""
        time = (self.fraction - _READ_FROM) / (_READ_TO - _READ_FROM)
        if time <= 0:
            return 0.0
        if time >= 1:
            return 1.0
        slices = len(self._read_by) - 1
        index = int(time * slices)
        low, high = self._read_by[index : index + 2]
        return low + (high - low) * (time * slices - index)

    def _pass_shards(self, read: float) -> list[Event]:
        events: list[Event] = []
        while self._shard < int(read * self.cfg.shards):
            self._shard += 1
            events.append(
                _log(
                    "ok",
                    f"shard {self._shard:03}/{self.cfg.shards:03} verified "
                    f"{self._total / self.cfg.shards:.2f}GB sha256={self.rng.getrandbits(48):012x}",
                )
            )
        return events

    def _tensor_lines(self, read: float, count: int) -> list[Event]:
        newest = min(bisect_right(self._ends, read * self._total), len(self._tensors) - 1)
        lines: list[Event] = []
        first = max(self._next_tensor, newest - count + 1)
        self._next_tensor = max(first, newest + 1) if count else self._next_tensor
        for tensor in self._tensors[first : newest + 1]:
            shape = "x".join(map(str, tensor.shape))
            kind = "fp32" if len(tensor.shape) == 1 else self.cfg.quantization
            device = f"gpu{self.rng.randrange(_DEVICES)}"
            size = f"{tensor.gigabytes * 1000:.1f}MB" if tensor.gigabytes >= 1e-3 else "<1MB"
            lines.append(_log("debug", f"{tensor.name} [{shape}] {kind} {size} -> {device}"))
        if lines and self.rng.random() < 0.12:
            lines.append(self._remark())
        return lines

    def _remark(self) -> Log:
        r = self.rng
        return self.pick(
            (
                _log(
                    "info",
                    f"page cache hit {r.uniform(61, 97):.1f}%, readahead {r.choice((4, 8, 16))}MiB",
                ),
                _log(
                    "info",
                    f"quant error rms={r.uniform(0.8, 3.9):.2f}e-3 max={r.uniform(1, 6):.1f}e-2",
                ),
                _log(
                    "info",
                    f"pinned staging buffer {r.randint(2, 16)}/16, dma queue {r.randint(8, 64)}",
                ),
                _log(
                    "warn",
                    f"slow read {r.randint(120, 480)}ms on stripe {r.randrange(12)}, using replica",
                ),
            )
        )

    def _measure(self, read: float) -> list[Event]:
        size = read * self._total
        rate = (size - self._last_read) / self._since_sample if self._since_sample else 0.0
        self._last_read, self._since_sample = size, 0.0
        return [
            Metric("load.rate", rate, "GB/s"),
            Metric("load.size", size, "GB"),
            Metric("load.tensors", bisect_right(self._ends, size + 1e-9)),
            Metric("load.shard", self._shard),
            self._memory(read),
        ]

    def _memory(self, read: float) -> Grid:
        """Every device fills from the left; the cell being written is the brightest."""
        rows = []
        for shades, offset in zip(self._shades, self._offsets, strict=True):
            filled = int(_CELLS * (read if read == 1 else read * offset))
            busy = [1.0] if 0 < read < 1 else []
            rows.append(tuple((shades[:filled] + busy + [0.0] * _CELLS)[:_CELLS]))
        return Grid("load.memory", tuple(rows))

    def _plan_stages(self) -> list[tuple[float, Log]]:
        """Fixed lines at the start and at the end, by share of the segment."""
        cfg, r = self.cfg, self.rng
        count = len(self._tensors)
        parameters = self._total * 8 / _BITS[cfg.quantization]
        return [
            (0.0, _log("info", f"resolving {cfg.model} revision {r.getrandbits(28):07x}")),
            (0.01, _log("info", f"arch=decoder layers={cfg.layers} hidden={cfg.hidden_size}")),
            (
                0.02,
                _log("info", f"{parameters:.1f}B parameters, {count} tensors, {self._total:.1f}GB"),
            ),
            (0.035, _log("debug", f"index has {cfg.shards} shards, strategy=mmap+direct")),
            (0.05, _log("info", f"mapping layers to {_DEVICES} devices, dtype={cfg.quantization}")),
            (0.9, _log("ok", f"all {count} tensors in place, 0 missing, 0 unexpected")),
            (0.92, _log("info", f"allocating kv cache {r.uniform(4, 18):.1f}GB, paged")),
            (
                0.94,
                _log(
                    "info",
                    f"compiling graph: {r.randint(1800, 5200)} nodes, {r.randint(90, 260)} fused",
                ),
            ),
            (0.965, _log("info", f"warmup batch 1x512 {r.uniform(80, 240):.1f}ms")),
            (0.98, _log("info", f"warmup batch 8x2048 {r.uniform(300, 900):.1f}ms")),
            (1.0, _log("ok", f"{cfg.model} ready")),
        ]


def _tensors(cfg: ModelLoadConfig) -> list[Tensor]:
    hidden = cfg.hidden_size
    shapes: list[tuple[str, tuple[int, ...]]] = [("embed.weight", (_VOCABULARY, hidden))]
    for layer in range(cfg.layers):
        shapes += [
            (f"layers.{layer}.{name}", shape)
            for name, shape in (
                ("attn.q", (hidden, hidden)),
                ("attn.k", (hidden, hidden // 8)),
                ("attn.v", (hidden, hidden // 8)),
                ("attn.out", (hidden, hidden)),
                ("ffn.gate", (hidden, hidden * 7 // 2)),
                ("ffn.up", (hidden, hidden * 7 // 2)),
                ("ffn.down", (hidden * 7 // 2, hidden)),
                ("norm.attn", (hidden,)),
                ("norm.ffn", (hidden,)),
            )
        ]
    shapes += [("norm.weight", (hidden,)), ("head.weight", (hidden, _VOCABULARY))]
    return [Tensor(name, shape, _gigabytes(shape, cfg.quantization)) for name, shape in shapes]


def _gigabytes(shape: tuple[int, ...], quantization: str) -> float:
    if len(shape) == 1:
        return shape[0] * 4 / 1e9
    return shape[0] * shape[1] * _BITS[quantization] / 8 / 1e9


def _log(level: Level, text: str) -> Log:
    return Log("loader", level, text)
