"""Reusable AURA UI theme, navigation, branding, and explanation components."""

from src.ui.branding import (
    AURA_SQUIRCLE_SVG,
    render_chat_hero,
    render_footer,
    render_nav,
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
    "AURA_SQUIRCLE_SVG",
    "inject_luminous_theme",
    "render_nav",
    "render_footer",
    "render_chat_hero",
    "render_page_header",
    "render_status_pill",
    "ALGORITHM_EXPLANATIONS",
    "get_algorithm_explanation",
    "render_algorithm_explanation",
]
