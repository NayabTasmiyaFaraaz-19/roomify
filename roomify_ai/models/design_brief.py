"""Data model for a locally generated, rule-based design brief."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DesignBrief:
    """A transparent text concept; it is not a provider-generated design."""

    title: str
    room_context: str
    design_direction: str
    palette: tuple[str, ...]
    furniture: tuple[str, ...]
    lighting: tuple[str, ...]
    finishes_and_decor: tuple[str, ...]
    budget_note: str
    user_instructions: str
    limitations: tuple[str, ...]
