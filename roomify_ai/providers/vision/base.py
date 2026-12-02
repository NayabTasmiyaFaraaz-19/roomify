"""Contract that concrete vision-provider adapters must implement."""

from typing import Mapping, Protocol


class VisionProviderError(Exception):
    """Base exception for a configured vision provider failure."""


class VisionProviderUnavailable(VisionProviderError):
    """The provider is unavailable or its quota has been reached."""


class VisionProviderTimeout(VisionProviderError):
    """The provider did not respond within its configured timeout."""


class VisionAnalysisProvider(Protocol):
    """Adapter contract for a vision API that can inspect an image."""

    name: str
    model: str

    def analyze_room(
        self,
        image_bytes: bytes,
        mime_type: str,
        room_notes: str | None = None,
    ) -> Mapping[str, object]:
        """Return room_type, visible_objects, style_observations, and caveats."""
