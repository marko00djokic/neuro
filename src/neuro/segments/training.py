"""Pretends to train a model: the numbers follow formulas, nothing is learned."""

import math
import random
from collections import deque

from neuro.core.config import TrainingConfig
from neuro.core.events import Event, Grid, Level, Log, Metric, Progress
from neuro.segments.base import MainSegment, Pulse, Rhythm

_COLUMNS = 48  # history kept in the gradient heatmap
_COLUMN_EVERY = 0.5  # seconds
_BLOCKS = ("attn.q", "attn.k", "attn.out", "ffn.up", "ffn.down", "norm")


class Training(MainSegment):
    name = "training"
    cfg: TrainingConfig

    def __init__(self, cfg: TrainingConfig, rng: random.Random) -> None:
        super().__init__(cfg, rng)
        self.total_steps = max(1, round(self.length * cfg.steps_per_second))
        self._rhythm = Rhythm(rng, cfg.lines_per_second, longest_burst=4)
        self._column = Pulse(rng, _COLUMN_EVERY)
        self._step = 0
        self._logged = 0
        self._noise = 0.0
        self._spike = 0.0
        self._loss = cfg.start_loss
        self._best = math.inf
        self._phases = [rng.uniform(0, math.tau) for _ in range(cfg.layers)]
        self._heat: deque[list[float]] = deque(
            [[0.0] * cfg.layers for _ in range(_COLUMNS)], maxlen=_COLUMNS
        )
        self._opening = self._introduce()

    def play(self, dt: float) -> list[Event]:
        events: list[Event] = self._opening
        self._opening = []
        while self._step < int(self.fraction * self.total_steps):
            events += self._next_step()
        for _ in range(self._rhythm.tick(dt)):
            events.append(self._step_line() if self._step > self._logged else self._detail())
        columns = self._column.tick(dt)
        for _ in range(min(columns, _COLUMNS)):
            self._heat.append(self._gradients())
        if columns:
            events.append(Grid("train.gradients", tuple(zip(*self._heat, strict=True))))
        if self.fraction == 1:
            events.append(_log("ok", f"run finished at step {self._step}, best {self._best:.4f}"))
        events.append(Progress(f"step {self._step}/{self.total_steps}", self.fraction))
        return events

    def _introduce(self) -> list[Event]:
        cfg, r = self.cfg, self.rng
        return [
            _log("info", f"run {r.getrandbits(32):08x} steps={self.total_steps} world=64"),
            _log("info", f"adamw lr={cfg.learning_rate:.1e} betas=(0.9,0.95) wd=0.1 clip=1.0"),
            _log("info", f"warmup {self._warmup_steps()} steps, then cosine decay"),
        ]

    # --- the curves ---

    def _next_step(self) -> list[Event]:
        self._step += 1
        cfg, r = self.cfg, self.rng
        self._noise = 0.8 * self._noise + r.gauss(0, 0.6)
        self._spike *= 0.72
        events: list[Event] = []
        if r.random() < cfg.spike_chance:
            self._spike = r.uniform(0.25, 0.7)
            events.append(_log("warn", f"loss spike at step {self._step}, gradients clipped"))
        trend = self._trend()
        self._loss = max(0.0, trend * (1 + 0.018 * self._noise + self._spike))
        events += [
            Metric("train.step", self._step),
            Metric("train.loss", self._loss),
            Metric("train.lr", self.learning_rate()),
            Metric("train.grad_norm", self._grad_norm()),
        ]
        if self._step % cfg.eval_every == 0:
            events += self._evaluate(trend)
        if self._step % cfg.checkpoint_every == 0:
            events += self._checkpoint()
        return events

    def _trend(self) -> float:
        """Falls quickly at first and flattens towards the final loss."""
        done = self._step / self.total_steps
        fall = (math.exp(-6 * done) - math.exp(-6)) / (1 - math.exp(-6))
        return self.cfg.final_loss + (self.cfg.start_loss - self.cfg.final_loss) * fall

    def _warmup_steps(self) -> int:
        return int(self.cfg.warmup * self.total_steps)

    def learning_rate(self) -> float:
        warmup = self._warmup_steps()
        if self._step <= warmup:
            return self.cfg.learning_rate * self._step / max(1, warmup)
        decay = (self._step - warmup) / max(1, self.total_steps - warmup)
        # Decays to a tenth of the peak.
        return self.cfg.learning_rate * (0.1 + 0.45 * (1 + math.cos(math.pi * decay)))

    def _grad_norm(self) -> float:
        done = self._step / self.total_steps
        return (0.35 + 0.9 * math.exp(-4 * done)) * math.exp(0.09 * self._noise) + 4 * self._spike

    def _gradients(self) -> list[float]:
        """One value per layer: slow waves, stronger near the output, brighter on a spike."""
        strength = min(1.0, 0.35 + 0.3 * self._grad_norm())
        depth = max(1, self.cfg.layers - 1)
        return [
            min(
                1.0,
                max(
                    0.05,
                    strength * (0.55 + 0.45 * layer / depth)
                    + 0.18 * math.sin(self.elapsed * 0.35 + phase)
                    + self.rng.gauss(0, 0.05),
                ),
            )
            for layer, phase in enumerate(self._phases)
        ]

    # --- log lines ---

    def _step_line(self) -> Log:
        self._logged = self._step
        rate = self.cfg.steps_per_second * self.rng.uniform(0.94, 1.05)
        return _log(
            "info",
            f"step {self._step:>5} loss={self._loss:.4f} lr={self.learning_rate():.2e} "
            f"gn={self._grad_norm():.3f} {rate:.2f}it/s",
        )

    def _detail(self) -> Log:
        r = self.rng
        layer = f"layers.{r.randrange(self.cfg.layers)}.{r.choice(_BLOCKS)}"
        return _log(
            "debug",
            self.pick(
                (
                    f"{layer} grad={r.lognormvariate(-4, 0.6):.2e} upd={r.uniform(4, 26):.1f}e-4",
                    f"{layer} mean={r.gauss(0, 3):+.2f}e-4 std={r.uniform(0.6, 2.4):.2f}e-2",
                    f"microbatch {r.randrange(8)}/8 seq=8192 pad={r.uniform(0, 3):.1f}% "
                    f"fwd={r.uniform(38, 61):.0f}ms bwd={r.uniform(80, 130):.0f}ms",
                    f"attn entropy {r.uniform(1.8, 4.9):.2f} dead={r.uniform(0, 0.7):.2f}% {layer}",
                    f"loss scale 2^{r.randint(14, 17)}, overflow 0/{r.randint(200, 900)}",
                    f"tokens {self._step * 4_194_304 / 1e9:.2f}B, "
                    f"{r.uniform(1.6, 2.3):.2f}M tok/s, mfu {r.uniform(41, 53):.1f}%",
                    f"expert balance {r.uniform(0.91, 0.99):.3f} aux={r.uniform(1, 9):.2f}e-3",
                )
            ),
        )

    def _evaluate(self, trend: float) -> list[Event]:
        r = self.rng
        loss = trend * r.uniform(1.02, 1.07)
        accuracy = 78 * math.exp(-0.22 * loss) + r.uniform(-1, 1)
        better = loss < self._best
        self._best = min(self._best, loss)
        return [
            _log(
                "ok" if better else "info",
                f"eval step {self._step} loss={loss:.4f} ppl={math.exp(min(loss, 20)):.2f} "
                f"acc={max(0, accuracy):.1f}%{' best' if better else ''}",
            )
        ]

    def _checkpoint(self) -> list[Event]:
        r = self.rng
        return [
            _log(
                "ok",
                f"checkpoint step-{self._step:06} saved {r.uniform(138, 144):.1f}GB "
                f"in {r.uniform(3, 9):.1f}s",
            )
        ]


def _log(level: Level, text: str) -> Log:
    return Log("train", level, text)
