"""Registry of all segments. Never imports Textual."""

from neuro.segments.base import Segment

SEGMENTS: dict[str, type[Segment]] = {}
