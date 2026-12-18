"""AURA Home Page — entry point with top nav, animated hero, 5 clickable cards, and footer."""

from __future__ import annotations

import streamlit as st

from src.llm.gemini_client import GeminiClient
from src.ui import inject_luminous_theme, render_footer, render_nav
from src.ui.home import inject_home_css, render_home_cards, render_home_hero


@st.cache_resource(show_spinner=False)
def _get_cached_gemini_status() -> dict[str, object]:
    """Cache Gemini client status across Home page reruns."""
    return GeminiClient().status()


def main() -> None:
    """Render the AURA Home page."""
    st.set_page_config(
        page_title="AURA — Classical AI Assistant",
        page_icon="✨",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_luminous_theme()
    inject_home_css()
    render_nav(active="app.py", llm_status=_get_cached_gemini_status())
    render_home_hero()
    render_home_cards()
    render_footer()


if __name__ == "__main__":
    main()
