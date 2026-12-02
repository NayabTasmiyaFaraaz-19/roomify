"""Read local application settings from environment variables."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _positive_integer(name: str, default: int) -> int:
    """Read a positive integer setting, falling back to its safe default."""
    raw_value = os.getenv(name)
    if raw_value is None:
        return default

    try:
        value = int(raw_value)
    except ValueError:
        return default

    return value if value > 0 else default


@dataclass(frozen=True)
class Settings:
    """Settings used by the application as later phases are implemented."""

    environment: str
    default_currency: str
    max_upload_mb: int
    max_image_pixels: int
    max_image_side: int
    storage_dir: Path
    history_database: Path
    gemini_api_key: str | None
    gemini_model: str
    vision_timeout_ms: int


def _storage_directory() -> Path:
    """Resolve configured storage inside the project unless an absolute path is set."""
    configured = Path(os.getenv("ROOMIFY_STORAGE_DIR", "data/uploads"))
    if not configured.is_absolute():
        configured = PROJECT_ROOT / configured
    return configured.resolve()


def _history_database() -> Path:
    """Resolve the local history database path from the project settings."""
    configured = Path(os.getenv("ROOMIFY_HISTORY_DB", "data/roomify_history.sqlite3"))
    if not configured.is_absolute():
        configured = PROJECT_ROOT / configured
    return configured.resolve()


settings = Settings(
    environment=os.getenv("ROOMIFY_ENV", "development"),
    default_currency=os.getenv("ROOMIFY_DEFAULT_CURRENCY", "INR").upper(),
    max_upload_mb=_positive_integer("ROOMIFY_MAX_UPLOAD_MB", 10),
    max_image_pixels=_positive_integer("ROOMIFY_MAX_IMAGE_PIXELS", 25_000_000),
    max_image_side=_positive_integer("ROOMIFY_MAX_IMAGE_SIDE", 2048),
    storage_dir=_storage_directory(),
    history_database=_history_database(),
    gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
    gemini_model=os.getenv("ROOMIFY_GEMINI_MODEL", "gemini-3.1-flash-lite").strip(),
    vision_timeout_ms=_positive_integer("ROOMIFY_VISION_TIMEOUT_MS", 90_000),
)
