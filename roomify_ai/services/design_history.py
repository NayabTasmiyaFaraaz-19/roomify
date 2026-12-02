"""Application service for saving, reading, and deleting local design history."""

from dataclasses import asdict, is_dataclass
from typing import Any

from roomify_ai.models import SavedDesign
from roomify_ai.services.image_processing import ImageUploadResult
from roomify_ai.repositories.history_repository import (
    HistoryRepositoryError,
    delete_design_record,
    list_design_records,
    save_design_record,
)


class DesignHistoryError(RuntimeError):
    """A safe message for design-history operations."""


def _optional_record(value: Any) -> dict | None:
    if value is None:
        return None
    if is_dataclass(value):
        return asdict(value)
    raise DesignHistoryError("A design result has an unsupported format and could not be saved.")


def save_design(
    *,
    room_upload: ImageUploadResult,
    preferences: dict,
    room_analysis: Any = None,
    design_brief: Any = None,
    recommendations: Any = None,
    generated_images: tuple[Any, ...] = (),
) -> str:
    """Save a snapshot and a copy of its prepared photo to the local SQLite database."""
    theme = str(preferences.get("theme", "Design"))
    room_type = getattr(room_analysis, "room_type", "") if room_analysis is not None else ""
    title = f"{room_type.title()} · {theme}" if room_type else f"{theme} room design"
    payload = {
        "upload_id": room_upload.upload_id,
        "display_name": room_upload.display_name,
        "preferences": preferences,
        "room_analysis": _optional_record(room_analysis),
        "design_brief": _optional_record(design_brief),
        "recommendations": _optional_record(recommendations),
    }
    try:
        return save_design_record(
            title=title,
            theme=theme,
            budget=int(preferences.get("budget", 0)),
            currency=str(preferences.get("currency", "INR")),
            photo_bytes=room_upload.preview_bytes,
            photo_mime_type=room_upload.content_type,
            payload=payload,
            generated_images=tuple(
                {
                    "image_bytes": image.image_bytes,
                    "mime_type": image.content_type,
                    "model": image.model,
                }
                for image in generated_images
            ),
        )
    except HistoryRepositoryError as exc:
        raise DesignHistoryError(str(exc)) from exc


def list_saved_designs() -> list[SavedDesign]:
    """Load saved snapshots from local SQLite storage."""
    try:
        return list_design_records()
    except HistoryRepositoryError as exc:
        raise DesignHistoryError(str(exc)) from exc


def delete_saved_design(design_id: str) -> bool:
    """Delete one saved snapshot, including its database-stored photo copy."""
    try:
        return delete_design_record(design_id)
    except HistoryRepositoryError as exc:
        raise DesignHistoryError(str(exc)) from exc
