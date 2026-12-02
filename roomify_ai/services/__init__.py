"""Application workflow and domain services."""

from .image_processing import (
    ImageSaveError,
    ImageUploadError,
    ImageUploadResult,
    delete_room_image,
    process_room_image,
)
from .room_analysis import (
    RoomAnalysisError,
    RoomAnalysisInvalidResponse,
    RoomAnalysisTimeout,
    RoomAnalysisUnavailable,
    analyze_room,
    normalize_room_analysis,
)
from .image_generation import (
    DesignGenerationError,
    DesignGenerationInvalidImage,
    DesignGenerationTimeout,
    DesignGenerationUnavailable,
    DesignPromptError,
    build_redesign_prompt,
    generate_design_concept,
    generate_design_concepts,
)
from .design_brief import create_design_brief
from .recommendations import create_recommendations
from .design_history import (
    DesignHistoryError,
    delete_saved_design,
    list_saved_designs,
    save_design,
)
from .report_pdf import ReportGenerationError, build_design_report_pdf

__all__ = [
    "ImageSaveError",
    "ImageUploadError",
    "ImageUploadResult",
    "delete_room_image",
    "process_room_image",
    "RoomAnalysisError",
    "RoomAnalysisInvalidResponse",
    "RoomAnalysisTimeout",
    "RoomAnalysisUnavailable",
    "analyze_room",
    "normalize_room_analysis",
    "DesignGenerationError",
    "DesignGenerationInvalidImage",
    "DesignGenerationTimeout",
    "DesignGenerationUnavailable",
    "DesignPromptError",
    "build_redesign_prompt",
    "generate_design_concept",
    "generate_design_concepts",
    "create_design_brief",
    "create_recommendations",
    "DesignHistoryError",
    "delete_saved_design",
    "list_saved_designs",
    "save_design",
    "ReportGenerationError",
    "build_design_report_pdf",
]
