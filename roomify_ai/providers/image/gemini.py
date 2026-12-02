"""Gemini Nano Banana adapter for reference-photo redesigns."""

import base64
import binascii

from .base import ImageProviderTimeout, ImageProviderUnavailable


class GeminiImageGenerationProvider:
    """Ask one Gemini image model to edit a supplied room photograph."""

    name = "Google Gemini"

    def __init__(self, api_key: str, model: str, timeout_ms: int) -> None:
        if not api_key.strip():
            raise ValueError("A Gemini API key is required.")
        if not model.strip():
            raise ValueError("A Gemini image model name is required.")
        self._api_key = api_key
        self.model = model
        self._timeout_ms = timeout_ms

    def generate_concept(
        self,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
    ) -> bytes:
        """Send the prepared photo and prompt; return the first generated image."""
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise ImageProviderUnavailable(
                "The Gemini package is not installed. Install the project requirements first."
            ) from exc

        try:
            with genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=self._timeout_ms),
            ) as client:
                interaction = client.interactions.create(
                    model=self.model,
                    input=[
                        {"type": "text", "text": prompt},
                        {
                            "type": "image",
                            "data": base64.b64encode(image_bytes).decode("utf-8"),
                            "mime_type": mime_type,
                        },
                    ],
                    response_format={"type": "image", "image_size": "1K"},
                )
        except Exception as exc:
            status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
            if not isinstance(status_code, int):
                status_code = None
            exception_name = type(exc).__name__.lower()
            if isinstance(exc, TimeoutError) or "timeout" in exception_name or status_code in (408, 504):
                raise ImageProviderTimeout(
                    "Gemini image generation timed out. Your photo and preferences are still in this session."
                ) from exc
            if status_code == 429:
                raise ImageProviderUnavailable(
                    "Gemini image-generation quota or rate limit was reached. Check the API project’s limits and billing settings."
                ) from exc
            if status_code in (401, 403):
                raise ImageProviderUnavailable(
                    "Google rejected the API key or project access for image generation. Check the key and project status."
                ) from exc
            if status_code in (400, 404):
                raise ImageProviderUnavailable(
                    "Google rejected the image-generation request or model. Check the configured image model."
                ) from exc
            if status_code is not None and status_code >= 500:
                api_message = getattr(exc, "message", None)
                if isinstance(api_message, str) and api_message.strip():
                    api_message = api_message.replace(self._api_key, "[hidden key]")
                    api_message = " ".join(api_message.split())[:200]
                    message = f"Google Gemini returned server error {status_code}: {api_message}"
                else:
                    message = f"Google Gemini returned server error {status_code}. Retry later."
                raise ImageProviderUnavailable(message) from exc
            if "connect" in exception_name or "network" in exception_name:
                raise ImageProviderUnavailable(
                    "Roomify could not connect to Gemini. Check your internet connection and retry."
                ) from exc
            raise ImageProviderUnavailable(
                "Gemini could not generate the concept image. Your photo and preferences remain in this session."
            ) from exc

        output_image = getattr(interaction, "output_image", None)
        encoded_image = getattr(output_image, "data", None)
        if not isinstance(encoded_image, str) or not encoded_image.strip():
            raise ImageProviderUnavailable("Gemini returned no concept image. Try again later.")
        try:
            return base64.b64decode(encoded_image, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ImageProviderUnavailable("Gemini returned an unreadable concept image.") from exc
