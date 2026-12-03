"""Free Hugging Face ZeroGPU image-editing Space adapter."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from typing import Any
from urllib.parse import quote, urljoin, urlsplit
from io import BytesIO

import requests
from PIL import Image

from .base import ImageProviderError, ImageProviderTimeout, ImageProviderUnavailable


SPACE_URL = "https://devalenya-qwen-image-2-1-studio.hf.space"
SPACE_HOST = "devalenya-qwen-image-2-1-studio.hf.space"
MAX_RESPONSE_BYTES = 12 * 1024 * 1024


class HuggingFaceSpaceImageProvider:
    """Generate a room redesign through the public, shared ZeroGPU Space."""

    name = "Hugging Face Spaces"
    model = "Qwen Image 2.1 GGUF Studio"

    def __init__(self, *, timeout_seconds: int = 300) -> None:
        self.timeout_seconds = timeout_seconds
        self._session = requests.Session()
        self._uploaded_digest: str | None = None
        self._uploaded_path: str | None = None

    @staticmethod
    def _check_response(response: requests.Response) -> None:
        """Translate common free-service HTTP failures into clear user messages."""
        if response.status_code in (402, 429):
            raise ImageProviderUnavailable(
                "The free Hugging Face GPU allowance is unavailable or used up. Wait for it to reset and try again; Roomify will not use a paid service."
            )
        if response.status_code in (502, 503, 504):
            raise ImageProviderUnavailable(
                "The free image service is temporarily busy or restarting. Try again later."
            )
        if response.status_code in (401, 403):
            raise ImageProviderUnavailable(
                "The public image service denied this request. No paid request was made."
            )
        response.raise_for_status()

    @staticmethod
    def _format_service_error(data: Any) -> str:
        """Show a short provider error instead of hiding every failure behind one message."""
        if isinstance(data, dict):
            detail = data.get("error") or data.get("message") or data.get("detail") or data
        else:
            detail = data
        if isinstance(detail, (dict, list)):
            detail = json.dumps(detail, ensure_ascii=False)
        text = " ".join(str(detail).split())
        lowered = text.lower()
        if any(word in lowered for word in ("quota", "gpu time", "rate limit", "too many requests")):
            return (
                "The free Hugging Face GPU allowance is unavailable or used up. "
                "Wait for it to reset and try again; Roomify will not use a paid service."
            )
        if any(word in lowered for word in ("out of memory", "cuda oom", "memory error")):
            return "The shared image model ran out of GPU memory. Try again later or use a smaller photo."
        if any(word in lowered for word in ("starting", "loading", "unavailable", "overloaded")):
            return "The free image service is starting or busy. Wait a little and try again."
        if not text or text in {"None", "null"}:
            return "The hosted model returned an unspecified error. Try again later."
        if "traceback" in lowered:
            text = text.split("Traceback", 1)[-1].strip()
            text = text.split("\\n")[-1]
        return f"The hosted model reported: {text[:240]}"

    def _upload(self, image_bytes: bytes, mime_type: str) -> str:
        digest = hashlib.sha256(image_bytes).hexdigest()
        if digest == self._uploaded_digest and self._uploaded_path:
            return self._uploaded_path

        response = self._session.post(
            f"{SPACE_URL}/gradio_api/upload",
            files={"files": ("room.png", image_bytes, mime_type)},
            timeout=(15, 90),
        )
        self._check_response(response)
        uploaded = response.json()
        if not isinstance(uploaded, list) or not uploaded or not isinstance(uploaded[0], str):
            raise ImageProviderUnavailable("The free image service rejected the room photo.")
        self._uploaded_digest = digest
        self._uploaded_path = uploaded[0]
        return uploaded[0]

    def generate_concept(self, image_bytes: bytes, mime_type: str, prompt: str) -> bytes:
        """Upload one photo and request one seeded variation."""
        if not image_bytes:
            raise ImageProviderError("Choose a room photo before generating a redesign.")

        source_path = self._upload(image_bytes, mime_type)
        seed = secrets.randbelow(2**31 - 1)
        with Image.open(BytesIO(image_bytes)) as room_photo:
            width, height = room_photo.size
        aspect_ratio = self._choose_aspect_ratio(width, height)
        # The public Space's /generate API uses the "Edit an image" mode and a
        # Gradio FileData reference. Twenty steps are a quicker preview setting.
        payload = {
            "prompt": prompt,
            "mode": "Edit an image",
            "reference": {
                "path": source_path,
                "meta": {"_type": "gradio.FileData"},
            },
            "aspect_ratio": aspect_ratio,
            "steps": 20,
            "seed": seed,
            "randomize_seed": False,
        }
        try:
            started = self._session.post(
                f"{SPACE_URL}/gradio_api/call/v2/generate",
                json=payload,
                timeout=(15, 60),
            )
            self._check_response(started)
            event_id = started.json().get("event_id")
            if not isinstance(event_id, str) or not event_id:
                raise ImageProviderUnavailable("The free image service did not accept the request.")

            with self._session.get(
                f"{SPACE_URL}/gradio_api/call/generate/{event_id}",
                stream=True,
                timeout=(15, self.timeout_seconds),
            ) as events:
                self._check_response(events)
                event_name = ""
                for raw_line in events.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    if raw_line.startswith("event:"):
                        event_name = raw_line.partition(":")[2].strip()
                    elif raw_line.startswith("data:"):
                        data = json.loads(raw_line.partition(":")[2].strip())
                        if event_name == "error":
                            raise ImageProviderUnavailable(self._format_service_error(data))
                        if event_name != "complete":
                            continue
                        return self._extract_image(data)
        except requests.Timeout as exc:
            raise ImageProviderTimeout(
                "The free image service took too long. Try again later."
            ) from exc
        except requests.RequestException as exc:
            raise ImageProviderUnavailable(
                "Could not connect to the free image service. Check the internet connection and try again."
            ) from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise ImageProviderUnavailable(
                "The free image service returned an unexpected response. Try again later."
            ) from exc
        raise ImageProviderUnavailable("The free image service ended before returning an image.")

    @staticmethod
    def _choose_aspect_ratio(width: int, height: int) -> str:
        """Choose the closest supported ratio so the edited room is not squared by default."""
        ratio = width / height
        if ratio >= 1.4:
            return "Landscape · 16:9"
        if ratio > 1.05:
            return "Landscape · 4:3"
        if ratio <= 0.7:
            return "Portrait · 9:16"
        if ratio < 0.95:
            return "Portrait · 3:4"
        return "Square · 1:1"

    def _extract_image(self, data: Any) -> bytes:
        """Decode the image data returned by the Space's public API."""
        result = data[0] if isinstance(data, list) and data else data
        if not isinstance(result, dict):
            raise ImageProviderUnavailable("The free image service did not return a usable image.")

        image_uri = result.get("image_data")
        if isinstance(image_uri, str) and "," in image_uri:
            image = base64.b64decode(image_uri.partition(",")[2], validate=True)
            if not image or len(image) > MAX_RESPONSE_BYTES:
                raise ImageProviderUnavailable("The generated image exceeded the allowed size.")
            return image

        file_url = result.get("url")
        if isinstance(file_url, str):
            parsed = urlsplit(file_url)
            if parsed.netloc and parsed.netloc != SPACE_HOST:
                raise ImageProviderUnavailable("The free image service returned an unexpected file location.")
            download_url = urljoin(SPACE_URL, file_url)
        else:
            file_path = result.get("path")
            if not isinstance(file_path, str) or not file_path:
                raise ImageProviderUnavailable("The free image service did not return an image file.")
            download_url = f"{SPACE_URL}/gradio_api/file={quote(file_path, safe='/')}"

        with self._session.get(download_url, stream=True, timeout=(15, 60)) as response:
            self._check_response(response)
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_RESPONSE_BYTES:
                raise ImageProviderUnavailable("The generated image exceeded the allowed size.")
            chunks = bytearray()
            for chunk in response.iter_content(chunk_size=64 * 1024):
                chunks.extend(chunk)
                if len(chunks) > MAX_RESPONSE_BYTES:
                    raise ImageProviderUnavailable("The generated image exceeded the allowed size.")
        if chunks:
            return bytes(chunks)
        raise ImageProviderUnavailable("The free image service did not return a usable image.")
