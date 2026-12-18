"""Reusable Luminous Intelligence UI theme, branding, and explanation components."""

from src.ui.branding import (
    render_aura_sidebar,
    render_chat_hero,
    render_page_header,
    render_status_pill,
)
from src.ui.explanations import (
    ALGORITHM_EXPLANATIONS,
    get_algorithm_explanation,
    render_algorithm_explanation,
)
from src.ui.theme import PALETTE, inject_luminous_theme

__all__ = [
    "PALETTE",
    "inject_luminous_theme",
    "render_aura_sidebar",
    "render_chat_hero",
    "render_page_header",
    "render_status_pill",
    "ALGORITHM_EXPLANATIONS",
    "get_algorithm_explanation",
    "render_algorithm_explanation",
]
