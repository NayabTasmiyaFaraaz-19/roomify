"""Provider contract and safe errors for image generation."""

from typing import Protocol


class ImageProviderError(Exception):
    """Base exception for image-generation failures."""


class ImageProviderTimeout(ImageProviderError):
    """The image provider exceeded its configured timeout."""


class ImageProviderUnavailable(ImageProviderError):
    """The image provider or model could not complete the request."""


class ImageGenerationProvider(Protocol):
    """Adapter contract for one image-to-image redesign request."""

    name: str
    model: str

    def generate_concept(
        self,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
    ) -> bytes:
        """Return raw image bytes for one generated concept."""
