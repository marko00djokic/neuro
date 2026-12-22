"""Registry of all segments. Never imports Textual."""

from neuro.segments.base import Segment
from neuro.segments.inference import Inference
from neuro.segments.model_load import ModelLoad
from neuro.segments.network_log import NetworkLog
from neuro.segments.telemetry import Telemetry
from neuro.segments.training import Training

_ALL: tuple[type[Segment], ...] = (ModelLoad, Training, Inference, Telemetry, NetworkLog)

SEGMENTS: dict[str, type[Segment]] = {segment.name: segment for segment in _ALL}
