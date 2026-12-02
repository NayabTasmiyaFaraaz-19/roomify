"""Normalize structured room-analysis responses from a vision adapter."""

from collections.abc import Mapping

from roomify_ai.models import RoomAnalysis
from roomify_ai.providers import (
    VisionAnalysisProvider,
    VisionProviderError,
    VisionProviderTimeout,
    VisionProviderUnavailable,
)


class RoomAnalysisError(Exception):
    """A user-safe room analysis failure."""


class RoomAnalysisUnavailable(RoomAnalysisError):
    """The configured analysis provider is unavailable."""


class RoomAnalysisTimeout(RoomAnalysisError):
    """The configured analysis provider timed out."""


class RoomAnalysisInvalidResponse(RoomAnalysisError):
    """The provider response did not match the expected schema."""


def _required_text(payload: Mapping[str, object], field: str) -> str:
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip():
        raise RoomAnalysisInvalidResponse(f"The analysis response is missing a valid {field} value.")
    return value.strip()


def _text_list(payload: Mapping[str, object], field: str) -> tuple[str, ...]:
    value = payload.get(field)
    if not isinstance(value, list):
        raise RoomAnalysisInvalidResponse(f"The analysis response has an invalid {field} list.")

    items: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise RoomAnalysisInvalidResponse(f"The analysis response has an invalid item in {field}.")
        items.append(item.strip())
    return tuple(items)


def normalize_room_analysis(payload: object, provider: str, model: str) -> RoomAnalysis:
    """Validate provider output and convert lists into an immutable domain model."""
    if not isinstance(payload, Mapping):
        raise RoomAnalysisInvalidResponse("The analysis provider returned an unreadable response.")
    if not provider.strip() or not model.strip():
        raise RoomAnalysisInvalidResponse("The analysis provider metadata is incomplete.")

    return RoomAnalysis(
        room_type=_required_text(payload, "room_type"),
        visible_objects=_text_list(payload, "visible_objects"),
        style_observations=_text_list(payload, "style_observations"),
        caveats=_text_list(payload, "caveats"),
        provider=provider.strip(),
        model=model.strip(),
    )


def analyze_room(
    provider: VisionAnalysisProvider,
    image_bytes: bytes,
    mime_type: str,
    room_notes: str | None = None,
) -> RoomAnalysis:
    """Call an explicitly configured provider and normalize its response.

    This function does not choose a provider or make calls when no adapter is
    supplied. Provider adapters must handle credentials and network timeouts.
    """
    try:
        response = provider.analyze_room(image_bytes, mime_type, room_notes)
    except VisionProviderTimeout as exc:
        raise RoomAnalysisTimeout(
            "Room analysis took too long. Retry later; manually entered room notes remain in this session."
        ) from exc
    except VisionProviderUnavailable as exc:
        raise RoomAnalysisUnavailable(str(exc)) from exc
    except VisionProviderError as exc:
        raise RoomAnalysisUnavailable(
            "Room analysis is temporarily unavailable. Retry later; manually entered room notes remain in this session."
        ) from exc
    except Exception as exc:
        raise RoomAnalysisUnavailable(
            "Room analysis could not be completed. Retry later; manually entered room notes remain in this session."
        ) from exc

    return normalize_room_analysis(response, provider.name, provider.model)
