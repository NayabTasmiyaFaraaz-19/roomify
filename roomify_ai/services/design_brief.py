"""Build a simple design brief locally without network or AI calls."""

from roomify_ai.models import DesignBrief, RoomAnalysis


_THEME_DETAILS = {
    "modern": {
        "direction": "Keep the layout visually calm with simple shapes and a restrained accent color.",
        "palette": ("warm white or soft greige base", "charcoal or deep green accent", "natural wood detail"),
    },
    "scandinavian": {
        "direction": "Favor a light, uncluttered feel with practical storage and warm natural textures.",
        "palette": ("soft white base", "pale wood tone", "muted sage or dusty blue accent"),
    },
    "futuristic": {
        "direction": "Use clean forms and a small number of cool-toned accents while keeping the room practical.",
        "palette": ("cool white or light grey base", "deep navy accent", "small brushed-metal detail"),
    },
}


def create_design_brief(
    *,
    theme: str,
    budget: int | float,
    currency: str = "INR",
    room_notes: str = "",
    design_instructions: str = "",
    room_analysis: RoomAnalysis | None = None,
) -> DesignBrief:
    """Return a deterministic text concept using only data already in the session."""
    details = _THEME_DETAILS.get(theme.strip().lower(), _THEME_DETAILS["modern"])
    observations: list[str] = []
    if room_analysis is not None:
        if room_analysis.room_type:
            observations.append(f"Room type noted by the earlier analysis: {room_analysis.room_type}.")
        if room_analysis.visible_objects:
            observations.append("Previously observed items: " + ", ".join(room_analysis.visible_objects[:8]) + ".")
    if room_notes.strip():
        observations.append("Your room notes: " + room_notes.strip())
    room_context = " ".join(observations) if observations else "No room-specific details were supplied, so this brief stays general."

    amount = f"{budget:,.0f}" if float(budget).is_integer() else f"{budget:,.2f}"
    budget_note = (
        f"Treat {currency} {amount} as your approximate spending ceiling. This template does not price items or verify that a design fits the budget; "
        "check local product, delivery, labor, and tax costs before buying."
    )
    return DesignBrief(
        title=f"{theme.strip()} room concept",
        room_context=room_context,
        design_direction=details["direction"],
        palette=details["palette"],
        furniture=(
            "Keep useful existing furniture where it fits the room.",
            "Prioritize compact or multi-purpose storage; check clearances and measurements before purchasing.",
        ),
        lighting=(
            "Use daylight where possible and add separate ambient and task lighting.",
            "Plan around existing electrical points and use a qualified electrician for changes.",
        ),
        finishes_and_decor=(
            "Apply the theme with reversible paint, textiles, or small accessories before considering major changes.",
            "Keep doorways and everyday walking paths clear.",
        ),
        budget_note=budget_note,
        user_instructions=design_instructions.strip(),
        limitations=(
            "Generated locally from a fixed template; no AI or external service was used for this concept.",
            "No redesigned image, measured layout, product price, or budget fit is provided or verified.",
        ),
    )
