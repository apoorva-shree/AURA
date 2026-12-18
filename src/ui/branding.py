"""AURA brand identity, firefly mascot SVG, sidebar navigation, and page headers."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

# Minimalist glowing firefly-inspired AI emblem (vector SVG)
AURA_FIREFLY_SVG = """
<svg width="36" height="36" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="AURA Firefly Emblem">
  <defs>
    <radialGradient id="auraCoreGlow" cx="50%" cy="55%" r="50%">
      <stop offset="0%" stop-color="#B6FF65" stop-opacity="1"/>
      <stop offset="65%" stop-color="#65DDA0" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#07130F" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <circle cx="24" cy="25" r="18" fill="url(#auraCoreGlow)" opacity="0.35"/>
  <!-- Left & right translucent intelligence wings -->
  <path d="M23 20C15 11 7 13 9 21C10.5 26 17 25 23 23Z" fill="#65DDA0" fill-opacity="0.28" stroke="#65DDA0" stroke-width="1.5"/>
  <path d="M25 20C33 11 41 13 39 21C37.5 26 31 25 25 23Z" fill="#65DDA0" fill-opacity="0.28" stroke="#65DDA0" stroke-width="1.5"/>
  <!-- Minimalist antennae -->
  <path d="M21.5 14C20 10.5 17.5 9.5 16 9" stroke="#B6FF65" stroke-width="1.5" stroke-linecap="round"/>
  <path d="M26.5 14C28 10.5 30.5 9.5 32 9" stroke="#B6FF65" stroke-width="1.5" stroke-linecap="round"/>
  <!-- Head & luminous abdomen -->
  <circle cx="24" cy="17" r="3.2" fill="#F2F7F0"/>
  <ellipse cx="24" cy="27.5" rx="4.6" ry="7.2" fill="#B6FF65"/>
  <ellipse cx="24" cy="29.5" rx="2.6" ry="4.2" fill="#F2F7F0" fill-opacity="0.75"/>
</svg>
"""

_NAV_ITEMS = (
    ("app.py", "AURA Chat", "💬"),
    ("pages/1_Task_Planner.py", "Task Planner", "📅"),
    ("pages/2_AI_Playground.py", "AI Playground", "🕸️"),
    ("pages/3_Probabilistic.py", "Probabilistic", "🎲"),
    ("pages/4_Memory.py", "Memory & Prefs", "🧠"),
)


def render_status_pill(label: str, variant: str = "emerald") -> str:
    """Return an HTML status pill badge safely escaped."""
    cls = {
        "lime": "aura-pill aura-pill-lime",
        "emerald": "aura-pill aura-pill-emerald",
        "warn": "aura-pill aura-pill-warn",
        "danger": "aura-pill aura-pill-danger",
    }.get(variant, "aura-pill")
    return f'<span class="{cls}">{html.escape(label)}</span>'


def render_aura_sidebar(
    active_page: str,
    llm_status: dict[str, Any] | None = None,
) -> None:
    """Render the branded AURA sidebar with navigation, mascot, and runtime status."""
    with st.sidebar:
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:0.75rem;padding:0.4rem 0.2rem 0.75rem 0.2rem;">
                <div class="aura-mascot-wrap" style="width:46px;height:46px;border-radius:13px;">
                    {AURA_FIREFLY_SVG}
                </div>
                <div>
                    <div class="aura-display-font" style="font-size:1.25rem;font-weight:700;line-height:1.1;color:#F2F7F0;">
                        AURA
                    </div>
                    <div style="font-size:0.74rem;color:#9BAFA1;margin-top:0.15rem;">
                        Luminous Intelligence
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if llm_status is not None:
            if llm_status.get("available"):
                badge = render_status_pill(
                    f"● Gemini Active ({llm_status.get('model', 'gemini')})", "lime"
                )
            else:
                badge = render_status_pill("● Offline Deterministic", "emerald")
            st.markdown(f'<div style="margin-bottom:0.85rem;">{badge}</div>', unsafe_allow_html=True)

        st.markdown(
            '<div style="font-size:0.72rem;font-weight:600;letter-spacing:0.08em;text-transform:uppercase;color:#9BAFA1;margin:0.35rem 0 0.45rem 0.2rem;">Workspace</div>',
            unsafe_allow_html=True,
        )

        for target, label, icon in _NAV_ITEMS:
            try:
                st.page_link(target, label=label, icon=icon)
            except Exception:
                # Fallback when running a single page file outside multipage context in tests
                prefix = "▸ " if target == active_page else ""
                st.markdown(f"{prefix}{icon} **{label}**")

        st.divider()


def render_chat_hero(llm_available: bool) -> None:
    """Render the welcome hero section on the main AURA Chat page."""
    mode_pill = (
        render_status_pill("Gemini Extraction + Python Algorithms", "lime")
        if llm_available
        else render_status_pill("100% Offline Deterministic Mode", "emerald")
    )
    st.markdown(
        f"""
        <div class="aura-hero">
            <div class="aura-hero-row">
                <div class="aura-mascot-wrap">
                    {AURA_FIREFLY_SVG}
                </div>
                <div style="flex:1;min-width:220px;">
                    <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.35rem;">
                        <span class="aura-kicker" style="margin-bottom:0;">AURA Assistant</span>
                        {mode_pill}
                    </div>
                    <h1 class="aura-hero-title">Your thinking companion. Ready to illuminate your next idea?</h1>
                    <p class="aura-hero-sub">
                        Every request is routed to real Python AI algorithms, checked by independent validation code,
                        and documented in an inspectable Decision Trace.
                    </p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(kicker: str, title: str, subtitle: str) -> None:
    """Render a consistent Luminous Intelligence page header card."""
    st.markdown(
        f"""
        <div class="aura-page-header">
            <span class="aura-kicker">{html.escape(kicker)}</span>
            <h1 style="margin:0;font-size:1.65rem;font-weight:700;">{html.escape(title)}</h1>
            <p style="margin:0.35rem 0 0 0;color:#9BAFA1;font-size:0.95rem;">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
