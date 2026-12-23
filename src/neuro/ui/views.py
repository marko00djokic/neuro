"""Which metrics and grids are shown, per main segment. Data only."""

from dataclasses import dataclass, field

from neuro.ui.theme import Role


@dataclass(frozen=True)
class Tile:
    metric: str
    label: str
    format: str  # for str.format with the value


@dataclass(frozen=True)
class ChartSpec:
    title: str
    lines: dict[str, Role] = field(default_factory=dict)  # metric name -> color
    limits: tuple[float, float] | None = None  # None = follow the data


@dataclass(frozen=True)
class View:
    chart: ChartSpec
    tiles: tuple[Tile, ...] = ()
    grid: str = ""
    grid_title: str = ""
    stream: bool = False  # show the panel with generated text


EMPTY = View(ChartSpec("no main segment"), grid_title="no main segment")

TELEMETRY_TILES = (
    Tile("gpu.load", "GPU", "{:.0f}%"),
    Tile("gpu.vram", "VRAM", "{:.1f} GB"),
    Tile("gpu.temp", "TEMP", "{:.0f}°C"),
    Tile("gpu.power", "POWER", "{:.0f} W"),
)
TELEMETRY_CHART = ChartSpec(
    "gpu load % / temp °C", {"gpu.load": "secondary", "gpu.temp": "warning"}, limits=(0, 100)
)

VIEWS = {
    "model_load": View(
        chart=ChartSpec("read throughput GB/s", {"load.rate": "primary"}),
        tiles=(
            Tile("load.size", "LOADED", "{:.1f} GB"),
            Tile("load.rate", "READ", "{:.1f} GB/s"),
            Tile("load.tensors", "TENSORS", "{:.0f}"),
            Tile("load.shard", "SHARD", "{:.0f}"),
        ),
        grid="load.memory",
        grid_title="device memory map",
    ),
    "training": View(
        chart=ChartSpec("loss", {"train.loss": "primary"}),
        tiles=(
            Tile("train.step", "STEP", "{:,.0f}"),
            Tile("train.loss", "LOSS", "{:.4f}"),
            Tile("train.lr", "LR", "{:.2e}"),
            Tile("train.grad_norm", "GRAD", "{:.3f}"),
        ),
        grid="train.gradients",
        grid_title="gradient norm by layer",
    ),
    "inference": View(
        chart=ChartSpec("tokens per second", {"infer.rate": "primary"}),
        tiles=(
            Tile("infer.rate", "TOK/S", "{:.1f}"),
            Tile("infer.tokens", "TOKENS", "{:,.0f}"),
            Tile("infer.latency", "LATENCY", "{:.1f} ms"),
            Tile("infer.context", "CONTEXT", "{:,.0f}"),
        ),
        grid="infer.attention",
        grid_title="attention",
        stream=True,
    ),
}
