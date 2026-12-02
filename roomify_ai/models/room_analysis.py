"""Validated, provider-neutral result structure for room analysis."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RoomAnalysis:
    """Structured observations returned by a configured vision provider."""

    room_type: str
    visible_objects: tuple[str, ...]
    style_observations: tuple[str, ...]
    caveats: tuple[str, ...]
    provider: str
    model: str
