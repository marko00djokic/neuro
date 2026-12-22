"""Background chatter of a fictional training cluster. No real network is touched."""

import random
from typing import ClassVar

from neuro.core.config import NetworkLogConfig
from neuro.core.events import Event, Level, Log
from neuro.segments.base import Rhythm, Segment

_SERVICES = ("scheduler", "param-server", "kv-store", "data-loader", "router", "tokenizer")
_METHODS = ("PullShard", "PushGrad", "Heartbeat", "LeaseRenew", "FetchBatch", "StatBlob", "Join")
_COLLECTIVES = ("all_reduce", "all_gather", "reduce_scatter", "broadcast", "barrier")
_DATASETS = ("web-crawl", "code-mix", "books-v3", "math-proofs", "dialog-sft", "wiki-multi")
_CODECS = ("zstd", "lz4", "raw")


class NetworkLog(Segment):
    name = "network_log"
    lane = "background"
    cfg: NetworkLogConfig

    def __init__(self, cfg: NetworkLogConfig, rng: random.Random) -> None:
        super().__init__(cfg, rng)
        self._rhythm = Rhythm(rng, cfg.lines_per_second)
        self._pod = rng.randint(8, 60)
        self._request = rng.randrange(1 << 20)
        self._term = rng.randint(3, 40)
        self._epoch = rng.randint(100, 900)
        self._follow_up: list[Event] = []

    def tick(self, dt: float) -> list[Event]:
        return [self._next() for _ in range(self._rhythm.tick(dt))]

    def _next(self) -> Event:
        if self._follow_up:
            return self._follow_up.pop(0)
        if self.rng.random() < self.cfg.incident_chance:
            return self._incident()
        lines, weights = zip(*self._LINES.items(), strict=True)
        return self.rng.choices(lines, weights)[0](self)

    # --- building blocks ---

    def _node(self) -> int:
        return self.rng.randrange(self.cfg.nodes)

    def _address(self, node: int | None = None) -> str:
        node = self._node() if node is None else node
        return f"10.{self._pod}.{node // 250}.{node % 250 + 2}"

    def _hash(self, digits: int = 8) -> str:
        return f"{self.rng.getrandbits(digits * 4):0{digits}x}"

    def _ms(self, typical: float) -> str:
        return f"{self.rng.lognormvariate(0, 0.5) * typical:.1f}ms"

    # --- ordinary lines ---

    def _rpc(self) -> Log:
        self._request += self.rng.randint(1, 40)
        r = self.rng
        return _log(
            "rpc",
            "debug",
            f"{r.choice(_SERVICES)}/{r.choice(_METHODS)} {self._address()}:{r.randint(7000, 7999)} "
            f"req={self._request:x} {r.choice((64, 128, 512, 2048, 8192))}B {self._ms(1.8)}",
        )

    def _collective(self) -> Log:
        r = self.rng
        size = r.choice((16, 32, 64, 128, 256))
        return _log(
            "cluster",
            "info",
            f"{r.choice(_COLLECTIVES)} group={r.randrange(16)} ranks={self.cfg.nodes} "
            f"bucket={size}MiB {r.uniform(21, 47):.1f}GB/s {self._ms(size / 14)}",
        )

    def _sync(self) -> Log:
        self._epoch += 1
        return _log(
            "cluster",
            "info",
            f"epoch {self._epoch} committed, quorum {self.cfg.nodes // 2 + 1}/{self.cfg.nodes}, "
            f"skew {self.rng.uniform(0.02, 0.9):.2f}ms",
        )

    def _heartbeat(self) -> Log:
        node = self._node()
        return _log(
            "cluster",
            "debug",
            f"heartbeat node-{node:03} {self._address(node)} rtt={self._ms(0.4)} "
            f"load={self.rng.uniform(0.55, 0.98):.2f} inflight={self.rng.randrange(64)}",
        )

    def _blob(self) -> Log:
        r = self.rng
        return _log(
            "storage",
            "debug",
            f"put blob/{self._hash(12)} part {r.randint(1, 64)}/64 "
            f"{r.uniform(18, 256):.1f}MiB {r.choice(_CODECS)} crc={self._hash()}",
        )

    def _replica(self) -> Log:
        return _log(
            "storage",
            "ok",
            f"checkpoint shard {self._hash()} replicated to "
            f"{self._address()}, {self._address()} in {self.rng.uniform(0.3, 4.2):.2f}s",
        )

    def _data(self) -> Log:
        r = self.rng
        return _log(
            "data",
            "info",
            f"prefetch {r.choice(_DATASETS)}-{r.randrange(2048):05}.bin "
            f"{r.randint(900, 4200)} docs, queue {r.randint(20, 64)}/64, "
            f"{r.uniform(1.1, 3.9):.2f}M tok/s",
        )

    def _route(self) -> Log:
        r = self.rng
        return _log(
            "net",
            "debug",
            f"flow {self._hash(6)} rail{r.randrange(8)} -> spine{r.randrange(4)} "
            f"ecn={r.uniform(0, 1.8):.2f}% credits={r.randint(120, 1024)}",
        )

    def _lease(self) -> Log:
        return _log(
            "consensus",
            "debug",
            f"lease renewed term={self._term} index={self._epoch * 97 + self._request % 97} "
            f"leader={self._address()} ttl=10s",
        )

    def _gc(self) -> Log:
        r = self.rng
        level = r.randint(0, 3)
        return _log(
            "storage",
            "info",
            f"compaction L{level}->L{level + 1} {r.randint(4, 40)} tables, "
            f"reclaimed {r.uniform(0.2, 9.5):.1f}GiB",
        )

    _LINES: ClassVar = {
        _rpc: 26,
        _collective: 20,
        _heartbeat: 14,
        _blob: 12,
        _data: 9,
        _route: 8,
        _sync: 5,
        _lease: 5,
        _replica: 3,
        _gc: 2,
    }

    # --- something goes wrong and recovers over the next lines ---

    def _incident(self) -> Event:
        node = self._node()
        who, where = f"node-{node:03}", self._address(node)
        story = self.rng.choice((self._slow_node, self._lost_link, self._new_leader))
        first, *self._follow_up = story(who, where)
        return first

    def _slow_node(self, who: str, where: str) -> list[Event]:
        late = self.rng.randint(180, 900)
        return [
            _log("cluster", "warn", f"straggler {who} {where}: {late}ms behind the median"),
            _log("scheduler", "info", f"rebalancing {self.rng.randint(2, 9)} shards from {who}"),
            _log("cluster", "ok", f"{who} back in step, lag {self.rng.uniform(1, 9):.1f}ms"),
        ]

    def _lost_link(self, who: str, where: str) -> list[Event]:
        rail = self.rng.randrange(8)
        return [
            _log("net", "error", f"link down {who} rail{rail}: remote CRC threshold exceeded"),
            _log("net", "warn", f"rerouting {self.rng.randint(8, 40)} flows via rail{rail ^ 1}"),
            _log("rpc", "warn", f"retry 1/5 {where} backoff={self.rng.randint(50, 400)}ms"),
            _log("net", "ok", f"link up {who} rail{rail} 400Gb/s, flows restored"),
        ]

    def _new_leader(self, who: str, where: str) -> list[Event]:
        self._term += 1
        votes = self.cfg.nodes // 2 + 1 + self.rng.randrange(max(1, self.cfg.nodes // 4))
        return [
            _log("consensus", "warn", f"leader timeout, starting election term={self._term}"),
            _log("consensus", "info", f"{who} received {votes}/{self.cfg.nodes} votes"),
            _log("consensus", "ok", f"leader elected {where} term={self._term}"),
        ]


def _log(source: str, level: Level, text: str) -> Log:
    return Log(source, level, text)
