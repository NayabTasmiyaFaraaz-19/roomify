"""Validate, normalize, resize, and locally store one room photograph."""

from dataclasses import dataclass
import hashlib
from io import BytesIO
from pathlib import Path
import uuid
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from roomify_ai.config import Settings, settings
from roomify_ai.storage import ImageStorage, ImageStorageError, LocalImageStorage


class ImageUploadError(ValueError):
    """A safe message for a problem the user can fix with the uploaded file."""


class ImageSaveError(RuntimeError):
    """A safe message for a local storage problem."""


@dataclass(frozen=True)
class ImageUploadResult:
    """Metadata and preview bytes for one validated image upload."""

    upload_id: str
    content_sha256: str
    display_name: str
    content_type: str
    size_bytes: int
    width: int
    height: int
    processed_width: int
    processed_height: int
    original_storage_key: str
    processed_storage_key: str
    preview_bytes: bytes


_FORMAT_DETAILS = {
    "JPEG": {"content_type": "image/jpeg", "extensions": {".jpg", ".jpeg"}},
    "PNG": {"content_type": "image/png", "extensions": {".png"}},
}


def _display_name(original_name: str) -> str:
    """Keep a short display-only basename; never use it as a storage path."""
    basename = original_name.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
    return basename[:200] or "uploaded image"


def _encode_processed_image(image: Image.Image, image_format: str) -> bytes:
    output = BytesIO()
    if image_format == "JPEG":
        image.convert("RGB").save(output, format="JPEG", quality=90, optimize=True)
    else:
        image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def process_room_image(
    original_name: str,
    image_bytes: bytes,
    *,
    app_settings: Settings = settings,
    storage: ImageStorage | None = None,
) -> ImageUploadResult:
    """Validate content and limits, make a normalized preview, and store both versions.

    The decoded file format is treated as authoritative; browser-provided MIME
    metadata is deliberately not used as proof of file content.
    """
    if not image_bytes:
        raise ImageUploadError("The selected file is empty. Choose a JPG or PNG image.")

    max_bytes = app_settings.max_upload_mb * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise ImageUploadError(
            f"The image is larger than the {app_settings.max_upload_mb} MB upload limit."
        )

    display_name = _display_name(original_name)
    extension = Path(display_name).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png"}:
        raise ImageUploadError("Unsupported file extension. Choose a JPG, JPEG, or PNG image.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(image_bytes)) as source:
                detected_format = source.format
                if detected_format not in _FORMAT_DETAILS:
                    raise ImageUploadError("The file content is not a supported JPEG or PNG image.")
                if extension not in _FORMAT_DETAILS[detected_format]["extensions"]:
                    raise ImageUploadError(
                        "The file extension does not match its image content. Rename it using the correct JPG or PNG extension."
                    )

                width, height = source.size
                if width <= 0 or height <= 0:
                    raise ImageUploadError("The image has invalid dimensions.")
                if width * height > app_settings.max_image_pixels:
                    raise ImageUploadError(
                        "The image dimensions are too large. Choose a smaller image."
                    )
                source.verify()

            # Reopen after verify() and fully decode before saving or previewing.
            with Image.open(BytesIO(image_bytes)) as source:
                source.load()
                normalized = ImageOps.exif_transpose(source)
                normalized.thumbnail(
                    (app_settings.max_image_side, app_settings.max_image_side),
                    Image.Resampling.LANCZOS,
                )
                processed_width, processed_height = normalized.size
                preview_bytes = _encode_processed_image(normalized, detected_format)

    except ImageUploadError:
        raise
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        SyntaxError,
        ValueError,
    ) as exc:
        raise ImageUploadError(
            "The file could not be decoded as a valid JPG or PNG image. Choose another image."
        ) from exc

    image_storage = storage or LocalImageStorage(app_settings.storage_dir)
    upload_id = f"img_{uuid.uuid4().hex}"
    saved_keys: list[str] = []
    try:
        original_key = image_storage.save_image(upload_id, "original", extension, image_bytes)
        saved_keys.append(original_key)
        processed_key = image_storage.save_image(upload_id, "processed", extension, preview_bytes)
        saved_keys.append(processed_key)
    except ImageStorageError as exc:
        for storage_key in saved_keys:
            try:
                image_storage.delete_image(storage_key)
            except ImageStorageError:
                pass
        raise ImageSaveError(
            "The image passed validation but could not be saved locally. Check the project folder permissions and try again."
        ) from exc

    return ImageUploadResult(
        upload_id=upload_id,
        content_sha256=hashlib.sha256(image_bytes).hexdigest(),
        display_name=display_name,
        content_type=_FORMAT_DETAILS[detected_format]["content_type"],
        size_bytes=len(image_bytes),
        width=width,
        height=height,
        processed_width=processed_width,
        processed_height=processed_height,
        original_storage_key=original_key,
        processed_storage_key=processed_key,
        preview_bytes=preview_bytes,
    )


def delete_room_image(
    result: ImageUploadResult,
    *,
    app_settings: Settings = settings,
    storage: ImageStorage | None = None,
) -> None:
    """Delete the original and processed local artifacts for an uploaded image."""
    image_storage = storage or LocalImageStorage(app_settings.storage_dir)
    image_storage.delete_image(result.original_storage_key)
    image_storage.delete_image(result.processed_storage_key)
