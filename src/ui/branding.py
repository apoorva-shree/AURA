"""AURA brand identity, squircle logo, top navigation bar, page headers, and footer."""

from __future__ import annotations

import html
import re
from typing import Any

import streamlit as st


def _flatten_html(raw: str) -> str:
    """Strip indentation/newlines so Streamlit Markdown never renders HTML as a code block."""
    return re.sub(r">\s+<", "><", " ".join(line.strip() for line in raw.splitlines())).strip()


# Minimalist purple glass squircle emblem (matches Home hero mascot)
AURA_SQUIRCLE_SVG = _flatten_html(
    """
    <svg width="26" height="22" viewBox="0 0 36 30" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="AURA Emblem">
      <rect x="2" y="2" width="32" height="26" rx="10" fill="url(#auraSqGrad)" stroke="rgba(205,180,255,0.85)" stroke-width="1.5"/>
      <ellipse cx="13" cy="13" rx="2.6" ry="4" fill="#09041c"/>
      <ellipse cx="23" cy="13" rx="2.6" ry="4" fill="#09041c"/>
      <circle cx="12.3" cy="11.5" r="0.9" fill="#FFFFFF"/>
      <circle cx="22.3" cy="11.5" r="0.9" fill="#FFFFFF"/>
      <path d="M14.5 19.5C16.2 21.3 19.8 21.3 21.5 19.5" stroke="#E3D4FF" stroke-width="1.6" stroke-linecap="round"/>
      <defs>
        <radialGradient id="auraSqGrad" cx="0.32" cy="0.22" r="0.9">
          <stop offset="0%" stop-color="#c3a2ff"/>
          <stop offset="45%" stop-color="#6f3cf5"/>
          <stop offset="100%" stop-color="#1a0a60"/>
        </radialGradient>
      </defs>
    </svg>
    """
)

_NAV_ITEMS = (
    ("app.py", "Home"),
    ("pages/0_AURA_Chat.py", "AURA Chat"),
    ("pages/1_Task_Planner.py", "Task Planner"),
    ("pages/2_AI_Playground.py", "AI Playground"),
    ("pages/3_Probabilistic.py", "Probabilistic"),
    ("pages/4_Memory.py", "Memory"),
)


def render_status_pill(label: str, variant: str = "violet") -> str:
    """Return an HTML status pill badge safely escaped."""
    cls = {
        "violet": "aura-pill aura-pill-violet",
        "orchid": "aura-pill aura-pill-orchid",
        "success": "aura-pill aura-pill-success",
        "lime": "aura-pill aura-pill-success",  # green strictly for genuine validated/success badges
        "emerald": "aura-pill aura-pill-violet",
        "warn": "aura-pill aura-pill-warn",
        "danger": "aura-pill aura-pill-danger",
    }.get(variant, "aura-pill")
    return f'<span class="{cls}">{html.escape(label)}</span>'


def render_nav(active: str, llm_status: dict[str, Any] | None = None) -> None:
    """Render the sticky full-width dark-glass top navigation bar."""
    with st.container(key="aura_topnav"):
        left_col, center_col, right_col = st.columns([1.45, 4.2, 1.55], vertical_alignment="center")

        with left_col:
            brand_html = _flatten_html(
                f"""
                <div style="display:flex;align-items:center;gap:0.55rem;">
                  <div class="aura-mascot-wrap" style="width:36px;height:32px;border-radius:11px;">
                    {AURA_SQUIRCLE_SVG}
                  </div>
                  <div>
                    <div class="aura-display-font" style="font-size:1.05rem;font-weight:700;line-height:1.05;color:#F5F0FF;letter-spacing:1.2px;">AURA</div>
                    <div style="font-size:0.68rem;color:#B7A8E6;line-height:1.1;">Luminous Intelligence</div>
                  </div>
                </div>
                """
            )
            st.markdown(brand_html, unsafe_allow_html=True)

        with center_col:
            nav_cols = st.columns(len(_NAV_ITEMS))
            for col, (target, label) in zip(nav_cols, _NAV_ITEMS):
                with col:
                    try:
                        st.page_link(target, label=label, use_container_width=True)
                    except Exception:
                        marker = "● " if target == active else ""
                        st.markdown(f"{marker}{label}")

        with right_col:
            if llm_status and llm_status.get("available"):
                pill = render_status_pill(
                    f"Gemini active ({llm_status.get('model', 'gemini')})", "success"
                )
            else:
                pill = render_status_pill("Offline mode", "violet")
            st.markdown(
                f'<div style="display:flex;justify-content:flex-end;">{pill}</div>',
                unsafe_allow_html=True,
            )


def render_footer() -> None:
    """Render the consistent 3-column AURA footer at the bottom of every page."""
    with st.container(key="aura_footer"):
        c1, c2, c3 = st.columns([1.6, 1.5, 1.5])
        with c1:
            col1_html = _flatten_html(
                f"""
                <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.4rem;">
                  <div class="aura-mascot-wrap" style="width:34px;height:30px;border-radius:10px;">
                    {AURA_SQUIRCLE_SVG}
                  </div>
                  <div class="aura-display-font" style="font-size:1rem;font-weight:700;color:#F5F0FF;letter-spacing:1px;">AURA</div>
                </div>
                <div style="font-size:0.84rem;color:#B7A8E6;line-height:1.45;">
                  Autonomous Understanding and Reasoning Assistant
                </div>
                """
            )
            st.markdown(col1_html, unsafe_allow_html=True)

        with c2:
            st.markdown(
                '<div style="font-size:0.75rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#C084FC;margin-bottom:0.35rem;">Pages</div>',
                unsafe_allow_html=True,
            )
            f_left, f_right = st.columns(2)
            footer_links = (
                ("app.py", "Home"),
                ("pages/0_AURA_Chat.py", "Chat"),
                ("pages/1_Task_Planner.py", "Planner"),
                ("pages/2_AI_Playground.py", "Playground"),
                ("pages/3_Probabilistic.py", "Probabilistic"),
                ("pages/4_Memory.py", "Memory"),
            )
            for idx, (target, label) in enumerate(footer_links):
                target_col = f_left if idx < 3 else f_right
                with target_col:
                    try:
                        st.page_link(target, label=label)
                    except Exception:
                        st.markdown(label)

        with c3:
            col3_html = _flatten_html(
                """
                <div style="font-size:0.75rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#C084FC;margin-bottom:0.35rem;">Architecture</div>
                <div style="font-size:0.84rem;color:#B7A8E6;line-height:1.45;margin-bottom:0.45rem;">
                  Deterministic algorithms, validated results, optional Gemini
                </div>
                <a href="https://github.com/apoorva-shree/AURA" target="_blank" rel="noopener noreferrer"
                   style="font-size:0.84rem;color:#DDD6FE;text-decoration:none;border-bottom:1px solid rgba(192,132,252,0.45);">
                   GitHub Repository ↗
                </a>
                """
            )
            st.markdown(col3_html, unsafe_allow_html=True)

        st.markdown(
            '<div style="text-align:center;color:#B7A8E6;font-size:0.78rem;margin-top:1rem;padding-top:0.7rem;border-top:1px solid rgba(139,92,246,0.2);">Built with Python and Streamlit. 2026</div>',
            unsafe_allow_html=True,
        )


def render_chat_hero(llm_available: bool) -> None:
    """Render the welcome hero section on the AURA Chat page."""
    mode_pill = (
        render_status_pill("Gemini Extraction + Python Algorithms", "success")
        if llm_available
        else render_status_pill("100% Offline Deterministic Mode", "violet")
    )
    hero_html = _flatten_html(
        f"""
        <div class="aura-hero">
          <div class="aura-hero-row">
            <div class="aura-mascot-wrap">{AURA_SQUIRCLE_SVG}</div>
            <div style="flex:1;min-width:220px;">
              <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.35rem;">
                <span class="aura-kicker" style="margin-bottom:0;">AURA Assistant</span>
                {mode_pill}
              </div>
              <h1 class="aura-hero-title">Your thinking companion. Ready to illuminate your next idea?</h1>
              <p class="aura-hero-sub">Every request is routed to real Python AI algorithms, checked by independent validation code, and documented in an inspectable Decision Trace.</p>
            </div>
          </div>
        </div>
        """
    )
    st.markdown(hero_html, unsafe_allow_html=True)


def render_page_header(kicker: str, title: str, subtitle: str) -> None:
    """Render a consistent dark-purple page header card."""
    header_html = _flatten_html(
        f"""
        <div class="aura-page-header">
          <span class="aura-kicker">{html.escape(kicker)}</span>
          <h1 style="margin:0;font-size:1.65rem;font-weight:700;">{html.escape(title)}</h1>
          <p style="margin:0.35rem 0 0 0;color:#B7A8E6;font-size:0.95rem;">{html.escape(subtitle)}</p>
        </div>
        """
    )
    st.markdown(header_html, unsafe_allow_html=True)
