"""Focused tests for local-only Roomify AI services."""

from io import BytesIO

import pytest
from PIL import Image

from roomify_ai.models import RoomAnalysis
from roomify_ai.services import (
    ImageUploadError,
    analyze_room,
    create_design_brief,
    create_recommendations,
    delete_room_image,
    normalize_room_analysis,
    process_room_image,
)
from roomify_ai.services.room_analysis import RoomAnalysisInvalidResponse
from roomify_ai.providers import VisionProviderError
from roomify_ai.config.settings import Settings


def _image_bytes(*, size=(320, 240), image_format="JPEG") -> bytes:
    output = BytesIO()
    Image.new("RGB", size, color=(220, 210, 195)).save(output, format=image_format)
    return output.getvalue()


def _settings(tmp_path, **overrides) -> Settings:
    values = {
        "environment": "test",
        "default_currency": "INR",
        "max_upload_mb": 1,
        "max_image_pixels": 1_000_000,
        "max_image_side": 128,
        "storage_dir": tmp_path / "uploads",
        "history_database": tmp_path / "history.sqlite3",
        "gemini_api_key": None,
        "gemini_model": "local-test-model",
        "vision_timeout_ms": 1000,
    }
    values.update(overrides)
    return Settings(**values)


def test_process_room_image_saves_bounded_preview_and_deletes(tmp_path):
    config = _settings(tmp_path)
    upload = process_room_image(
        "bedroom.jpg",
        _image_bytes(),
        app_settings=config,
    )

    assert upload.content_type == "image/jpeg"
    assert max(upload.processed_width, upload.processed_height) <= 128
    assert (config.storage_dir / upload.original_storage_key).is_file()
    assert (config.storage_dir / upload.processed_storage_key).is_file()
    delete_room_image(upload, app_settings=config)
    assert not (config.storage_dir / upload.original_storage_key).exists()
    assert not (config.storage_dir / upload.processed_storage_key).exists()


def test_process_room_image_rejects_invalid_extension_and_content(tmp_path):
    with pytest.raises(ImageUploadError, match="extension"):
        process_room_image("room.gif", _image_bytes(), app_settings=_settings(tmp_path))
    with pytest.raises(ImageUploadError, match="could not be decoded"):
        process_room_image("room.jpg", b"not an image", app_settings=_settings(tmp_path))


def test_normalize_room_analysis_validates_provider_payload():
    result = normalize_room_analysis(
        {
            "room_type": "bedroom",
            "visible_objects": ["bed", "cabinet"],
            "style_observations": ["neutral palette"],
            "caveats": ["dimensions not visible"],
        },
        provider="Test provider",
        model="local-test-model",
    )

    assert result.room_type == "bedroom"
    assert result.visible_objects == ("bed", "cabinet")
    with pytest.raises(RoomAnalysisInvalidResponse):
        normalize_room_analysis({"room_type": "", "visible_objects": [], "style_observations": [], "caveats": []}, "test", "model")


class _FailingVisionProvider:
    name = "test provider"
    model = "test model"

    def analyze_room(self, image_bytes, mime_type, room_notes=None):
        raise VisionProviderError("provider internal detail")


def test_analyze_room_returns_safe_error_on_provider_failure():
    from roomify_ai.services import RoomAnalysisUnavailable

    with pytest.raises(RoomAnalysisUnavailable, match="temporarily unavailable") as error:
        analyze_room(_FailingVisionProvider(), b"image", "image/jpeg")
    assert "provider internal detail" not in str(error.value)


def test_design_brief_is_deterministic_and_budget_is_only_a_ceiling():
    first = create_design_brief(theme="Scandinavian", budget=20000, room_notes="Small bedroom")
    second = create_design_brief(theme="Scandinavian", budget=20000, room_notes="Small bedroom")

    assert first == second
    assert "INR 20,000" in first.budget_note
    assert "does not price items" in first.budget_note


def test_recommendation_allocations_sum_to_entered_budget():
    results = create_recommendations(theme="Modern", budget=20001)
    assert sum(item.percentage for item in results.budget_allocations) == 100
    assert sum(item.amount for item in results.budget_allocations) == 20001
    assert len(results.palette) == 4
    assert all(color.hex_value.startswith("#") for color in results.palette)

    no_budget = create_recommendations(theme="Modern", budget=0)
    assert all(item.amount is None for item in no_budget.budget_allocations)


def test_room_specific_guidance_uses_existing_analysis():
    analysis = RoomAnalysis(
        room_type="bedroom",
        visible_objects=("bed",),
        style_observations=(),
        caveats=(),
        provider="test",
        model="test",
    )
    result = create_recommendations(theme="Modern", budget=0, room_analysis=analysis)

    assert any(item.category == "Bedroom option" for item in result.items)
    assert any("bedroom" in text.lower() for text in result.space_guidance)
