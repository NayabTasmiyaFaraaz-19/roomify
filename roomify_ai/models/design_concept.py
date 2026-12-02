"""In-session result for one conceptual redesign image."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DesignConcept:
    """A validated image concept returned by a configured image provider."""

    image_bytes: bytes
    content_type: str
    provider: str
    model: str


@dataclass(frozen=True)
class DesignConceptBatch:
    """Bounded redesign results and safe messages for any failed variations."""

    concepts: tuple[DesignConcept, ...]
    errors: tuple[str, ...]
