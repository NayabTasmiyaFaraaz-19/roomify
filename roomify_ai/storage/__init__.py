"""Image and report storage interfaces."""

from .image_storage import ImageStorage, ImageStorageError, LocalImageStorage

__all__ = ["ImageStorage", "ImageStorageError", "LocalImageStorage"]
