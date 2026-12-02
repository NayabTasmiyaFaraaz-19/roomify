"""Tests for local SQLite history and downloadable report creation."""

from io import BytesIO
from types import SimpleNamespace

from PIL import Image

from roomify_ai.models import RoomAnalysis
from roomify_ai.repositories import history_repository
from roomify_ai.services import (
    create_design_brief,
    create_recommendations,
    delete_saved_design,
    list_saved_designs,
    save_design,
    build_design_report_pdf,
)
from roomify_ai.services.image_processing import ImageUploadResult


def _prepared_photo() -> bytes:
    output = BytesIO()
    Image.new("RGB", (180, 120), color="#dfd8ca").save(output, format="PNG")
    return output.getvalue()


def test_save_list_delete_design_and_generate_pdf(tmp_path, monkeypatch):
    monkeypatch.setattr(
        history_repository,
        "settings",
        SimpleNamespace(history_database=tmp_path / "roomify_history.sqlite3"),
    )
    photo = _prepared_photo()
    room_upload = ImageUploadResult(
        upload_id="img_0123456789abcdef0123456789abcdef",
        content_sha256="sample-hash",
        display_name="sample-bedroom.png",
        content_type="image/png",
        size_bytes=len(photo),
        width=180,
        height=120,
        processed_width=180,
        processed_height=120,
        original_storage_key="sample-original.png",
        processed_storage_key="sample-processed.png",
        preview_bytes=photo,
    )
    preferences = {
        "room_notes": "Keep clear access to the door.",
        "theme": "Modern",
        "budget": 20000,
        "currency": "INR",
        "prompt": "Use warm neutrals.",
    }
    analysis = RoomAnalysis("bedroom", ("bed",), ("neutral palette",), (), "test", "test-model")
    brief = create_design_brief(theme="Modern", budget=20000, room_analysis=analysis)
    recommendations = create_recommendations(theme="Modern", budget=20000, room_analysis=analysis)

    design_id = save_design(
        room_upload=room_upload,
        preferences=preferences,
        room_analysis=analysis,
        design_brief=brief,
        recommendations=recommendations,
    )

    saved_designs = list_saved_designs()
    assert len(saved_designs) == 1
    saved = saved_designs[0]
    assert saved.design_id == design_id
    assert saved.photo_bytes == photo
    assert saved.payload["preferences"]["theme"] == "Modern"
    assert saved.payload["room_analysis"]["room_type"] == "bedroom"

    pdf = build_design_report_pdf(saved)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000

    assert delete_saved_design(design_id) is True
    assert list_saved_designs() == []
    assert delete_saved_design(design_id) is False
