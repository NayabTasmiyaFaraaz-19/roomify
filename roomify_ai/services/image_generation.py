"""Prompt construction and validation for conceptual redesign images."""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from roomify_ai.config import settings
from roomify_ai.models import DesignConcept, DesignConceptBatch, RoomAnalysis
from roomify_ai.providers import (
    ImageGenerationProvider,
    ImageProviderError,
    ImageProviderTimeout,
    ImageProviderUnavailable,
)


MAX_DESIGN_INSTRUCTIONS_CHARS = 1000
MAX_CONCEPT_IMAGE_BYTES = 12 * 1024 * 1024
MAX_DESIGN_VARIATIONS = 2


class DesignGenerationError(Exception):
    """A user-safe failure while preparing a conceptual redesign."""


class DesignGenerationTimeout(DesignGenerationError):
    """The image provider did not finish within the configured timeout."""


class DesignGenerationUnavailable(DesignGenerationError):
    """The image provider could not return a concept image."""


class DesignGenerationInvalidImage(DesignGenerationError):
    """The provider result could not be safely decoded as an image."""


class DesignPromptError(ValueError):
    """The submitted design preferences cannot be used to build a prompt."""


def build_redesign_prompt(
    *,
    theme: str,
    budget: int,
    currency: str,
    room_notes: str = "",
    design_instructions: str = "",
    room_analysis: RoomAnalysis | None = None,
) -> str:
    """Build a bounded, room-focused prompt with explicit realism limits."""
    clean_theme = theme.strip()
    if not clean_theme:
        raise DesignPromptError("Choose a design theme before generating a concept.")
    if budget < 0:
        raise DesignPromptError("The design budget cannot be negative.")
    if len(design_instructions) > MAX_DESIGN_INSTRUCTIONS_CHARS:
        raise DesignPromptError(
            f"Design instructions must be {MAX_DESIGN_INSTRUCTIONS_CHARS} characters or fewer."
        )

    prompt_parts = [
        "Create one photorealistic conceptual interior redesign using the supplied room photo as the reference.",
        f"Design theme: {clean_theme}.",
        f"Approximate furnishing and decor budget: {currency} {budget:,}. Use this only as qualitative guidance for modest choices; do not claim that pictured items have verified prices or fit the budget exactly.",
        "Keep the room recognizably the same room and preserve the camera viewpoint, visible room proportions, doors, windows, and other fixed architectural features as far as the photo allows.",
        "Do not invent measurements, remove structural features, add labels or text, or depict construction work. The output is an inspiration concept, not an architectural drawing.",
    ]

    if room_notes.strip():
        prompt_parts.append(f"User's room observations: {room_notes.strip()}")
    if room_analysis is not None:
        if room_analysis.room_type.strip():
            prompt_parts.append(f"Previously identified room type: {room_analysis.room_type.strip()}")
        observations = list(room_analysis.visible_objects)
        if observations:
            prompt_parts.append(
                "Previously identified visible objects to consider: " + "; ".join(observations)
            )
        style_notes = list(room_analysis.style_observations)
        if style_notes:
            prompt_parts.append("Previously identified style cues: " + "; ".join(style_notes))
    if design_instructions.strip():
        prompt_parts.append(f"Additional user design instructions: {design_instructions.strip()}")

    return "\n\n".join(prompt_parts)


def _normalize_generated_image(image_bytes: bytes) -> bytes:
    """Decode, bound, orient, and re-encode provider output as a clean PNG."""
    if not image_bytes:
        raise DesignGenerationInvalidImage("The image provider returned an empty result.")
    if len(image_bytes) > MAX_CONCEPT_IMAGE_BYTES:
        raise DesignGenerationInvalidImage("The generated concept image exceeded the configured size limit.")

    try:
        with Image.open(BytesIO(image_bytes)) as source:
            if source.format not in {"PNG", "JPEG", "WEBP"}:
                raise DesignGenerationInvalidImage("The provider result is not a supported image format.")
            width, height = source.size
            if width <= 0 or height <= 0 or width * height > settings.max_image_pixels:
                raise DesignGenerationInvalidImage("The generated concept image dimensions are too large.")
            source.verify()

        with Image.open(BytesIO(image_bytes)) as source:
            source.load()
            normalized = ImageOps.exif_transpose(source)
            output = BytesIO()
            normalized.save(output, format="PNG", optimize=True)
            return output.getvalue()
    except DesignGenerationInvalidImage:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise DesignGenerationInvalidImage(
            "The provider returned an image that could not be decoded safely."
        ) from exc


def generate_design_concept(
    provider: ImageGenerationProvider,
    *,
    image_bytes: bytes,
    mime_type: str,
    theme: str,
    budget: int,
    currency: str,
    room_notes: str = "",
    design_instructions: str = "",
    room_analysis: RoomAnalysis | None = None,
) -> DesignConcept:
    """Request one redesign and normalize its image result for the UI session."""
    prompt = build_redesign_prompt(
        theme=theme,
        budget=budget,
        currency=currency,
        room_notes=room_notes,
        design_instructions=design_instructions,
        room_analysis=room_analysis,
    )

    try:
        response_bytes = provider.generate_concept(image_bytes, mime_type, prompt)
    except ImageProviderTimeout as exc:
        raise DesignGenerationTimeout(str(exc)) from exc
    except ImageProviderError as exc:
        raise DesignGenerationUnavailable(str(exc)) from exc
    except Exception as exc:
        raise DesignGenerationUnavailable(
            "The redesign could not be completed. Your photo and preferences remain in this session."
        ) from exc

    return DesignConcept(
        image_bytes=_normalize_generated_image(response_bytes),
        content_type="image/png",
        provider=provider.name,
        model=provider.model,
    )


def generate_design_concepts(
    provider: ImageGenerationProvider,
    *,
    count: int,
    image_bytes: bytes,
    mime_type: str,
    theme: str,
    budget: int,
    currency: str,
    room_notes: str = "",
    design_instructions: str = "",
    room_analysis: RoomAnalysis | None = None,
) -> DesignConceptBatch:
    """Request at most two separate concepts and preserve partial successes."""
    if count < 1 or count > MAX_DESIGN_VARIATIONS:
        raise DesignPromptError(f"Choose between 1 and {MAX_DESIGN_VARIATIONS} concepts.")

    concepts: list[DesignConcept] = []
    errors: list[str] = []
    for _ in range(count):
        try:
            concepts.append(
                generate_design_concept(
                    provider,
                    image_bytes=image_bytes,
                    mime_type=mime_type,
                    theme=theme,
                    budget=budget,
                    currency=currency,
                    room_notes=room_notes,
                    design_instructions=design_instructions,
                    room_analysis=room_analysis,
                )
            )
        except DesignGenerationError as exc:
            errors.append(str(exc))

    return DesignConceptBatch(concepts=tuple(concepts), errors=tuple(errors))
