"""Free Hugging Face ZeroGPU image-editing Space adapter."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from typing import Any

import requests

from .base import ImageProviderError, ImageProviderTimeout, ImageProviderUnavailable


SPACE_URL = "https://prunaai-p-image-oss.hf.space"
MAX_RESPONSE_BYTES = 12 * 1024 * 1024


class HuggingFaceSpaceImageProvider:
    """Generate a room redesign through the public, shared ZeroGPU Space."""

    name = "Hugging Face Spaces"
    model = "PrunaAI/P-Image-OSS"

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
        # The public Space's documented /edit API accepts one source, an edit
        # instruction, seven optional reference images, resolution, prompt
        # upsampling, seed, and a randomize flag.
        payload = {
            "source": source_path,
            "instruction": prompt,
            "ref2": None,
            "ref3": None,
            "ref4": None,
            "ref5": None,
            "ref6": None,
            "ref7": None,
            "ref8": None,
            "resolution": "4 MP",
            "upsample": True,
            "seed": seed,
            "randomize": False,
        }
        try:
            started = self._session.post(
                f"{SPACE_URL}/gradio_api/call/v2/edit",
                json=payload,
                timeout=(15, 60),
            )
            self._check_response(started)
            event_id = started.json().get("event_id")
            if not isinstance(event_id, str) or not event_id:
                raise ImageProviderUnavailable("The free image service did not accept the request.")

            with self._session.get(
                f"{SPACE_URL}/gradio_api/call/edit/{event_id}",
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
    def _extract_image(data: Any) -> bytes:
        """Decode the image data returned by the Space's public API."""
        result = data[0] if isinstance(data, list) and data else data
        if isinstance(result, dict):
            image_uri = result.get("image_data")
            if isinstance(image_uri, str) and "," in image_uri:
                encoded = image_uri.partition(",")[2]
                image = base64.b64decode(encoded, validate=True)
                if not image or len(image) > MAX_RESPONSE_BYTES:
                    raise ImageProviderUnavailable("The generated image exceeded the allowed size.")
                return image
        raise ImageProviderUnavailable("The free image service did not return a usable image.")
