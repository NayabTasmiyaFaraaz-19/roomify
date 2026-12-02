"""Structured local recommendations and transparent budget guidance."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RecommendationItem:
    category: str
    suggestion: str
    reason: str


@dataclass(frozen=True)
class PaletteColor:
    name: str
    hex_value: str
    suggested_use: str


@dataclass(frozen=True)
class BudgetAllocation:
    category: str
    percentage: int
    amount: int | None


@dataclass(frozen=True)
class DesignRecommendations:
    items: tuple[RecommendationItem, ...]
    palette: tuple[PaletteColor, ...]
    space_guidance: tuple[str, ...]
    budget_allocations: tuple[BudgetAllocation, ...]
    budget: int
    currency: str
    assumptions: tuple[str, ...]
