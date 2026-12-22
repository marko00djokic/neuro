"""Pretends to answer prompts token by token. The answers come from templates."""

import random
from collections import deque

from neuro.core.config import InferenceConfig
from neuro.core.events import Event, Grid, Level, Log, Metric, Progress, Token
from neuro.segments import prose
from neuro.segments.base import MainSegment, Pulse, Rhythm

_SAMPLE = 0.25  # seconds between metric points
_ROWS, _COLUMNS = 24, 48  # attention heatmap


class Inference(MainSegment):
    name = "inference"
    cfg: InferenceConfig

    def __init__(self, cfg: InferenceConfig, rng: random.Random) -> None:
        super().__init__(cfg, rng)
        self._sample = Pulse(rng, _SAMPLE)
        self._rhythm = Rhythm(rng, cfg.lines_per_second, longest_burst=4)
        self._pace = 1.0  # wanders around the configured rate
        self._rate = 0.0  # measured, smoothed
        self._since_sample = 0.0
        self._fresh = 0  # tokens since the last sample
        self._total = 0
        self._context = 0
        self._request = rng.getrandbits(24)
        self._started = 0.0
        self._length = 0
        self._pending: deque[str] = deque()
        self._wait = 0.2  # until the next prompt or token
        self._position = 0
        self._anchors: dict[int, float] = {}
        self._attention = deque([[0.0] * _COLUMNS for _ in range(_ROWS)], maxlen=_ROWS)

    def play(self, dt: float) -> list[Event]:
        events: list[Event] = []
        self._wait -= dt
        while self._wait <= 0:
            events += self._next_token() if self._pending else self._next_request()
        if self._pending:
            events += [self._detail() for _ in range(self._rhythm.tick(dt))]
        self._since_sample += dt
        if self._sample.tick(dt):
            events += self._measure()
        if self.fraction == 1:
            events.append(_log("ok", f"draining, {self._total} tokens served"))
        events.append(Progress(f"serving, {self._total} tokens", self.fraction))
        return events

    # --- requests and tokens ---

    def _next_request(self) -> list[Event]:
        r = self.rng
        question = prose.prompt(r)
        self._pending.extend(prose.tokens(prose.answer(r)))
        self._request += r.randint(1, 900)
        self._started = self.elapsed
        self._length = len(self._pending)
        self._context = r.randint(self.cfg.context // 50, self.cfg.context * 3 // 4)
        self._anchors.clear()
        first = r.uniform(0.25, 0.7)
        self._wait += first
        return [
            _log(
                "info",
                f"req {self._request:07x} prompt={self._context} tok, slot {r.randrange(32)}",
            ),
            _log(
                "debug",
                f"prefill {self._context / first / 1000:.1f}k tok/s, ttft {first * 1000:.0f}ms",
            ),
            Token(f"\n> {question}\n"),
        ]

    def _next_token(self) -> list[Event]:
        r = self.rng
        self._pace += (1 - self._pace) * 0.04 + r.gauss(0, 0.04)
        self._pace = min(1.6, max(0.5, self._pace))
        self._wait += r.uniform(0.6, 1.4) / (self.cfg.tokens_per_second * self._pace)
        events: list[Event] = [Token(self._pending.popleft())]
        self._fresh += 1
        self._total += 1
        self._context += 1
        self._attend()
        if not self._pending:
            self._wait += r.uniform(0.4, 1.3)
            took = max(self.elapsed - self._started, 1e-3)
            events.append(
                _log(
                    "ok",
                    f"req {self._request:07x} done, {self._length} tok in {took:.2f}s, stop=eos",
                )
            )
        return events

    # --- numbers ---

    def _measure(self) -> list[Event]:
        measured = self._fresh / self._since_sample
        self._fresh, self._since_sample = 0, 0.0
        self._rate += (measured - self._rate) * 0.3
        return [
            Metric("infer.rate", self._rate, "tok/s"),
            Metric("infer.tokens", self._total),
            Metric("infer.latency", 1000 / (self.cfg.tokens_per_second * self._pace), "ms"),
            Metric("infer.context", self._context),
            self._grid(),
        ]

    def _attend(self) -> None:
        """Add the newest token's row: strong on recent tokens and on a few anchors."""
        r = self.rng
        self._position += 1
        if r.random() < 0.12:
            self._anchors[self._position] = r.uniform(0.4, 1.0)
        oldest = self._position - _COLUMNS + 1
        self._anchors = {at: weight for at, weight in self._anchors.items() if at >= oldest}
        row = [
            0.75 * 0.72 ** (_COLUMNS - 1 - column) + r.uniform(0.02, 0.16)
            for column in range(_COLUMNS)
        ]
        for at, weight in self._anchors.items():
            row[at - oldest] = weight * r.uniform(0.6, 1.0)
        self._attention.append(row)

    def _grid(self) -> Grid:
        # Older rows end earlier: a token cannot attend to what comes after it.
        return Grid(
            "infer.attention",
            tuple(
                tuple(row[age:] + [0.0] * age)
                for age, row in zip(range(_ROWS - 1, -1, -1), self._attention, strict=True)
            ),
        )

    def _detail(self) -> Log:
        r = self.rng
        return _log(
            "debug",
            self.pick(
                (
                    f"draft accepted {r.randint(2, 5)}/5, mean {r.uniform(2.4, 4.1):.2f}",
                    f"sampler t=0.7 top_p=0.95 entropy={r.uniform(0.2, 3.4):.2f} nats",
                    f"kv pages {r.randint(300, 1900)}/2048, prefix hit {r.uniform(40, 96):.0f}%",
                    f"batch {r.randint(6, 32)}/32 active, {r.randint(0, 9)} queued",
                    f"head {r.randrange(80)}.{r.randrange(64)} locked on "
                    f"tok {r.randrange(self._context)}",
                    f"logit max={r.uniform(12, 31):.2f} margin={r.uniform(0.1, 6):.2f}",
                    f"decode {r.uniform(9, 19):.1f}ms attn={r.uniform(3, 7):.1f} "
                    f"ffn={r.uniform(4, 9):.1f}",
                    f"evicted {r.randint(1, 40)} pages, oldest {r.uniform(2, 90):.0f}s",
                )
            ),
        )


def _log(level: Level, text: str) -> Log:
    return Log("infer", level, text)
