"""Create transparent, rule-based room suggestions without external services."""

from roomify_ai.models import (
    BudgetAllocation,
    DesignRecommendations,
    PaletteColor,
    RecommendationItem,
    RoomAnalysis,
)


_PALETTES = {
    "modern": (
        PaletteColor("Warm white", "#F5F2EC", "Main walls or larger surfaces"),
        PaletteColor("Charcoal", "#343A40", "Small accents, frames, or hardware"),
        PaletteColor("Natural oak", "#C49A6C", "Wood furniture or warm details"),
        PaletteColor("Muted sage", "#A8B5A2", "Textiles or one restrained accent"),
    ),
    "scandinavian": (
        PaletteColor("Soft white", "#F7F7F2", "Main walls or larger surfaces"),
        PaletteColor("Pale wood", "#D8BD91", "Furniture and natural texture"),
        PaletteColor("Dusty blue", "#91A9B7", "Small textile accents"),
        PaletteColor("Warm grey", "#D9D7D2", "Secondary neutral surfaces"),
    ),
    "futuristic": (
        PaletteColor("Cool white", "#F4F7FA", "Main walls or larger surfaces"),
        PaletteColor("Graphite", "#303640", "Small contrast details"),
        PaletteColor("Steel blue", "#6F91A8", "Accent textiles or decor"),
        PaletteColor("Silver grey", "#BCC5CC", "Limited metallic or glossy accents"),
    ),
}


def create_recommendations(
    *,
    theme: str,
    budget: int,
    currency: str = "INR",
    room_notes: str = "",
    room_analysis: RoomAnalysis | None = None,
) -> DesignRecommendations:
    """Build qualitative advice and an optional percentage-based planning guide."""
    theme_key = theme.strip().lower()
    palette = _PALETTES.get(theme_key, _PALETTES["modern"])
    room_type = room_analysis.room_type.lower() if room_analysis and room_analysis.room_type else ""
    objects = tuple(room_analysis.visible_objects) if room_analysis else ()
    object_text = " ".join(objects).lower()
    notes = room_notes.strip()

    items = [
        RecommendationItem(
            "Furniture",
            "Reuse sound furniture first; consider compact or multi-purpose storage only where you need it.",
            "Reusing items can reduce unnecessary purchases. Measure the room and check door swings and walking clearance first.",
        ),
        RecommendationItem(
            "Lighting",
            "Combine general room lighting with a separate task light near reading, working, or dressing areas.",
            "Separate light sources let you adapt the room to different activities. Work with existing electrical points unless changes are professionally planned.",
        ),
        RecommendationItem(
            "Finishes",
            f"Use the {theme.strip()} palette on a small sample area before painting a full wall or buying matching finishes.",
            "Paint and fabric can look different under the room's actual lighting; a sample helps you review the color in place.",
        ),
        RecommendationItem(
            "Accessories",
            "Choose a few coordinated textiles or wall accessories and leave clear paths around doors and furniture.",
            "A limited set of accents supports the theme while keeping everyday circulation usable.",
        ),
    ]
    if "bed" in object_text or "bedroom" in room_type:
        items.append(RecommendationItem(
            "Bedroom option",
            "If bedside space is tight, compare a narrow bedside shelf with a full-size table before buying.",
            "This is a conditional suggestion; the photo does not confirm dimensions or whether the item will fit.",
        ))
    elif "kitchen" in room_type:
        items.append(RecommendationItem(
            "Kitchen option",
            "Keep frequently used preparation items near the existing work area and avoid blocking appliance access.",
            "No plumbing, electrical, or cabinet dimensions have been assessed.",
        ))
    elif "living" in room_type:
        items.append(RecommendationItem(
            "Living-room option",
            "Keep the main seating route to doors and windows open; test furniture positions before moving heavy items.",
            "Exact spacing cannot be determined from a single photo.",
        ))

    percentages = (("Furniture and storage", 45), ("Lighting", 15), ("Finishes", 25), ("Accessories", 10), ("Reserve", 5))
    allocations: list[tuple[str, int | None]] = []
    if budget > 0:
        remaining = budget
        for index, (category, percentage) in enumerate(percentages):
            amount = remaining if index == len(percentages) - 1 else round(budget * percentage / 100)
            allocations.append((category, amount))
            remaining -= amount
    else:
        allocations = [(category, None) for category, _ in percentages]

    guidance = [
        "Keep a clear route between the entrance, main furniture, and windows where possible.",
        "Check actual wall, furniture, and doorway measurements before changing placement or purchasing items.",
        "Treat photo-based observations as incomplete; confirm outlets, fixtures, and hidden conditions in person.",
    ]
    if "bedroom" in room_type:
        guidance.insert(0, "In a bedroom, keep access to the bed and storage clear; test any layout change before moving heavy furniture.")
    elif "kitchen" in room_type:
        guidance.insert(0, "In a kitchen, preserve safe access to appliances, work surfaces, and exits.")
    if notes:
        guidance.append("Your notes were considered as context: " + notes)

    return DesignRecommendations(
        items=tuple(items),
        palette=palette,
        space_guidance=tuple(guidance),
        budget_allocations=tuple(
            BudgetAllocation(category, percentage, amount)
            for (category, percentage), (_, amount) in zip(percentages, allocations)
        ),
        budget=budget,
        currency=currency,
        assumptions=(
            "Suggestions are fixed, rule-based guidance generated locally; no AI provider or product catalogue was used.",
            "Budget percentages are a planning example based on your entered ceiling, not item prices, a quotation, or proof of affordability.",
            "Taxes, delivery, labor, product quality, local availability, measurements, and existing room conditions are not verified.",
        ),
    )
