"""A saved design retrieved from local history storage."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class SavedDesign:
    design_id: str
    created_at: datetime
    title: str
    theme: str
    budget: int
    currency: str
    photo_bytes: bytes
    photo_mime_type: str
    payload: dict[str, Any]
