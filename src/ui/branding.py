"""AURA brand identity, orb logo, top navigation bar, page headers, and footer."""

from __future__ import annotations

import html
import re
from typing import Any

import streamlit as st

from src.llm.gemini_client import GeminiClient


def _flatten_html(raw: str) -> str:
    """Strip indentation/newlines so Streamlit Markdown never renders HTML as a code block."""
    return re.sub(r">\s+<", "><", " ".join(line.strip() for line in raw.splitlines())).strip()


@st.cache_resource(show_spinner=False)
def _get_cached_llm_status() -> dict[str, Any]:
    """Cache Gemini availability metadata across Streamlit reruns."""
    return GeminiClient().status()


def render_aura_logo(size: int = 46) -> str:
    """Return pure-CSS + inline SVG animated orb logo markup of size L x L."""
    return _flatten_html(
        f"""
        <div class="aura-orb-logo" style="width:{size}px;height:{size}px;">
          <div class="aura-orb-glow"></div>
          <div class="aura-orb-rim"></div>
          <div class="aura-orb-face">
            <div class="aura-orb-eye aura-orb-eye-l"></div>
            <div class="aura-orb-eye aura-orb-eye-r"></div>
            <svg viewBox="0 0 28 14" fill="none" style="position:absolute;left:37%;top:62%;width:26%;height:13%">
              <path d="M3 3 Q14 13 25 3" stroke="#E3D4FF" stroke-width="3.5" stroke-linecap="round"/>
            </svg>
          </div>
        </div>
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
        "lime": "aura-pill aura-pill-success",
        "emerald": "aura-pill aura-pill-violet",
        "warn": "aura-pill aura-pill-warn",
        "danger": "aura-pill aura-pill-danger",
    }.get(variant, "aura-pill")
    return f'<span class="{cls}">{html.escape(label)}</span>'


def render_nav(active: str, llm_status: dict[str, Any] | None = None) -> None:
    """Render the sticky full-width top navigation bar."""
    status_info = llm_status if llm_status is not None else _get_cached_llm_status()
    with st.container(key="topnav"):
        left_col, center_col, right_col = st.columns([2.4, 6.2, 2.0], vertical_alignment="center")

        with left_col:
            left_html = _flatten_html(
                f"""
                <div style="display:flex;align-items:center;gap:12px;">
                  {render_aura_logo(46)}
                  <div>
                    <div class="aura-display-font" style="font-size:16px;font-weight:600;letter-spacing:2px;color:#F5F0FF;line-height:1.15;">AURA</div>
                    <div style="font-size:11px;line-height:1.25;color:#B7A8E6;white-space:nowrap;">
                      Autonomous Understanding<br>and<br>Reasoning Assistant
                    </div>
                  </div>
                </div>
                """
            )
            st.markdown(left_html, unsafe_allow_html=True)

        with center_col:
            with st.container(key="topnav_pills"):
                nav_cols = st.columns([1.0, 1.3, 1.5, 1.7, 1.6, 1.2])
                for col, (target, label) in zip(nav_cols, _NAV_ITEMS):
                    with col:
                        try:
                            st.page_link(target, label=label, use_container_width=True)
                        except Exception:
                            is_active = active in (target, label)
                            bg = "linear-gradient(135deg,#7C4DFF,#5B2FD6)" if is_active else "transparent"
                            fg = "#ffffff" if is_active else "#B7A8E6"
                            st.markdown(
                                f'<span style="display:inline-block;padding:7px 14px;border-radius:999px;background:{bg};color:{fg};font-size:13px;white-space:nowrap;">{html.escape(label)}</span>',
                                unsafe_allow_html=True,
                            )

        with right_col:
            is_active = bool(status_info.get("available"))
            dot_color = "#34D399" if is_active else "#F26A1B"
            label_txt = "Gemini active" if is_active else "Offline mode"
            tooltip = html.escape(
                f"Model: {status_info.get('model', 'gemini')} — {status_info.get('reason', '')}"
            )
            pill_html = _flatten_html(
                f"""
                <div style="display:flex;justify-content:flex-end;">
                  <span class="aura-nav-status" title="{tooltip}">
                    <span class="aura-nav-dot" style="background:{dot_color};box-shadow:0 0 8px {dot_color};"></span>
                    <span>{label_txt}</span>
                  </span>
                </div>
                """
            )
            st.markdown(pill_html, unsafe_allow_html=True)


def render_footer() -> None:
    """Render the full-width 4-column AURA footer flush to the bottom of every page."""
    with st.container(key="aura_footer"):
        c1, c2, c3, c4 = st.columns([1.8, 1.0, 1.0, 1.0], vertical_alignment="top")

        with c1:
            brand_html = _flatten_html(
                f"""
                <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
                  {render_aura_logo(30)}
                  <div class="aura-display-font" style="font-size:15px;font-weight:600;letter-spacing:2px;color:#F5F0FF;">AURA</div>
                </div>
                <div style="font-size:13px;color:#B7A8E6;line-height:1.45;margin-bottom:12px;">
                  Autonomous Understanding and Reasoning Assistant
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:8px;">
                  <span class="aura-footer-chip">Deterministic</span>
                  <span class="aura-footer-chip">Validated</span>
                  <span class="aura-footer-chip">Explainable</span>
                </div>
                """
            )
            st.markdown(brand_html, unsafe_allow_html=True)

        with c2:
            st.markdown('<div class="aura-footer-heading">EXPLORE</div>', unsafe_allow_html=True)
            for target, label in _NAV_ITEMS:
                try:
                    st.page_link(target, label=label)
                except Exception:
                    st.markdown(f'<span class="aura-footer-link">{html.escape(label)}</span>', unsafe_allow_html=True)

        with c3:
            cap_html = _flatten_html(
                """
                <div class="aura-footer-heading">CAPABILITIES</div>
                <div style="font-size:13px;color:#B7A8E6;line-height:1.9;">
                  Graph search<br>
                  Task scheduling<br>
                  Puzzle solving<br>
                  Bayesian inference<br>
                  Consent-gated memory
                </div>
                """
            )
            st.markdown(cap_html, unsafe_allow_html=True)

        with c4:
            proj_html = _flatten_html(
                """
                <div class="aura-footer-heading">PROJECT</div>
                <a class="aura-footer-link" href="https://github.com/apoorva-shree/AURA" target="_blank" rel="noopener noreferrer">GitHub repository</a>
                <a class="aura-footer-link" href="https://github.com/apoorva-shree/AURA#readme" target="_blank" rel="noopener noreferrer">Documentation</a>
                <a class="aura-footer-link" href="https://github.com/apoorva-shree/AURA/blob/main/docs/BENCHMARKS.md" target="_blank" rel="noopener noreferrer">Benchmarks</a>
                """
            )
            st.markdown(proj_html, unsafe_allow_html=True)

        bottom_html = _flatten_html(
            """
            <div class="aura-footer-bottom">
              <span>2026 AURA. Built with Python and Streamlit.</span>
              <span>Deterministic. Validated. Explainable.</span>
            </div>
            """
        )
        st.markdown(bottom_html, unsafe_allow_html=True)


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
            <div class="aura-mascot-wrap">{render_aura_logo(38)}</div>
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
