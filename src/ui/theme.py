"""AURA Dark Purple Theme & shared CSS for full-width header, inner content wrapper, logo, and footer."""

from __future__ import annotations

import streamlit as st

PALETTE: dict[str, str] = {
    "bg_primary": "#02010a",
    "bg_secondary": "#0c0620",
    "bg_panel": "rgba(18, 10, 46, 0.85)",
    "accent_primary": "#8B5CF6",
    "accent_deep": "#6D28D9",
    "accent_orchid": "#C084FC",
    "text_primary": "#F5F0FF",
    "text_muted": "#B7A8E6",
    "border": "rgba(139, 92, 246, 0.35)",
    "success": "#34D399",
    "warning": "#FBBF24",
    "danger": "#FB7185",
}

_SHARED_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --aura-bg: #02010a;
    --aura-bg-2: #0c0620;
    --aura-panel: rgba(18, 10, 46, 0.85);
    --aura-accent: #8B5CF6;
    --aura-deep: #6D28D9;
    --aura-orchid: #C084FC;
    --aura-text: #F5F0FF;
    --aura-muted: #B7A8E6;
    --aura-border: rgba(139, 92, 246, 0.35);
}

@keyframes auraFadeIn {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0px); }
}

@keyframes auraLogoBlink {
    0%, 92%, 100% { transform: scaleY(1); }
    96% { transform: scaleY(0.1); }
}

@keyframes auraLogoFloat {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-1.5px); }
}

/* Completely remove Streamlit sidebar & collapse controls */
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stSidebarNav"] {
    display: none !important;
    width: 0 !important;
}

/* Global canvas & flush layout */
html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--aura-bg) !important;
    color: var(--aura-text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

[data-testid="stHeader"] {
    height: 0 !important;
    min-height: 0 !important;
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}

.main .block-container,
[data-testid="stMainBlockContainer"] {
    padding: 0 !important;
    max-width: 100% !important;
}

/* Centered 1200px inner content wrapper for everything except full-width topnav & footer */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > .stElementContainer:not(:has(.st-key-topnav)):not(:has(.st-key-aura_footer)),
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:not(:has(.st-key-topnav)):not(:has(.st-key-aura_footer)) {
    max-width: 1200px !important;
    width: 100% !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding-left: 24px !important;
    padding-right: 24px !important;
    box-sizing: border-box !important;
}

h1, h2, h3, .aura-display-font {
    font-family: 'Space Grotesk', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
    color: var(--aura-text) !important;
}

code, pre {
    font-family: 'JetBrains Mono', monospace !important;
    background: rgba(18, 10, 46, 0.9) !important;
    color: #E9D5FF !important;
}

/* Pure CSS + inline SVG AURA Orb Logo */
.aura-orb-logo {
    position: relative;
    flex-shrink: 0;
    background: transparent;
}

.aura-orb-glow {
    position: absolute;
    inset: 0;
    border-radius: 50%;
    background: radial-gradient(circle at 50% 50%, rgba(150, 100, 255, .65) 0%, rgba(111, 60, 245, .32) 52%, rgba(111, 60, 245, 0) 72%);
}

.aura-orb-rim {
    position: absolute;
    inset: 7%;
    border-radius: 50%;
    border: 1px solid rgba(205, 180, 255, .28);
}

.aura-orb-face {
    position: absolute;
    inset: 0;
    filter: drop-shadow(0 0 4px rgba(150, 100, 255, .95));
    animation: auraLogoFloat 3.5s ease-in-out infinite;
    will-change: transform;
}

.aura-orb-eye {
    position: absolute;
    top: 33%;
    width: 15%;
    height: 26%;
    border-radius: 50%;
    background: radial-gradient(circle at 40% 30%, #f1e8ff, #9a6bff 70%);
    animation: auraLogoBlink 5s ease-in-out infinite;
    transform-origin: center;
    will-change: transform;
}

.aura-orb-eye-l { left: 28%; }
.aura-orb-eye-r { right: 28%; }

@media (prefers-reduced-motion: reduce) {
    .aura-orb-face, .aura-orb-eye { animation: none !important; }
}

/* Full-width flush Top Navigation Bar */
.st-key-topnav {
    position: sticky;
    top: 0;
    z-index: 100;
    width: 100% !important;
    min-height: 76px;
    background: rgba(8, 4, 24, 0.95);
    border-bottom: 1px solid rgba(139, 92, 246, 0.35);
    box-shadow: 0 1px 24px rgba(139, 92, 246, 0.25);
    border-radius: 0 !important;
    padding: 8px 24px;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    box-sizing: border-box;
}

.st-key-topnav > [data-testid="stVerticalBlock"] {
    width: 100% !important;
    gap: 0 !important;
}

/* Center pill group container */
.st-key-topnav_pills {
    background: rgba(139, 92, 246, 0.08);
    border: 1px solid rgba(139, 92, 246, 0.25);
    border-radius: 999px;
    padding: 4px;
    margin: 0 auto;
}

.st-key-topnav_pills > [data-testid="stVerticalBlock"],
.st-key-topnav_pills [data-testid="stHorizontalBlock"] {
    gap: 4px !important;
    align-items: center !important;
}

.st-key-topnav_pills [data-testid="stPageLink-NavLink"] {
    white-space: nowrap !important;
    overflow: visible !important;
    padding: 7px 14px !important;
    border-radius: 999px !important;
    color: #B7A8E6 !important;
    background: transparent !important;
    border: none !important;
    justify-content: center !important;
    min-height: 0 !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.st-key-topnav_pills [data-testid="stPageLink-NavLink"]:hover {
    color: #F5F0FF !important;
    background: rgba(139, 92, 246, 0.18) !important;
}

.st-key-topnav_pills [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: linear-gradient(135deg, #7C4DFF, #5B2FD6) !important;
    color: #ffffff !important;
    box-shadow: 0 0 16px rgba(124, 77, 255, 0.6) !important;
}

.st-key-topnav_pills [data-testid="stPageLink-NavLink"] p {
    font-size: 13px !important;
    font-weight: 500 !important;
    white-space: nowrap !important;
    overflow: visible !important;
    text-overflow: clip !important;
    color: inherit !important;
    margin: 0 !important;
}

@media (max-width: 900px) {
    .st-key-topnav {
        padding: 8px 14px;
    }
    .st-key-topnav_pills {
        overflow-x: auto !important;
        max-width: 100% !important;
    }
    .st-key-topnav_pills [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        width: max-content !important;
    }
}

/* Status pill */
.aura-nav-status {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 12px;
    color: #F5F0FF;
    border: 1px solid rgba(139, 92, 246, 0.35);
    background: rgba(139, 92, 246, 0.10);
    border-radius: 999px;
    padding: 6px 12px;
    white-space: nowrap;
}

.aura-nav-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    flex-shrink: 0;
}

/* Hero & Page Headers */
.aura-hero {
    background: linear-gradient(135deg, rgba(18, 10, 46, 0.92) 0%, rgba(12, 6, 32, 0.94) 65%, rgba(45, 20, 95, 0.72) 100%);
    border: 1px solid var(--aura-border);
    border-radius: 20px;
    padding: 1.45rem 1.75rem;
    margin-bottom: 1.15rem;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(192, 132, 252, 0.18);
}

.aura-hero-row {
    display: flex;
    align-items: center;
    gap: 1.1rem;
    flex-wrap: wrap;
}

.aura-mascot-wrap {
    width: 54px;
    height: 54px;
    border-radius: 15px;
    background: rgba(18, 10, 46, 0.9);
    border: 1px solid rgba(139, 92, 246, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.aura-hero-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.65rem;
    font-weight: 700;
    margin: 0;
    color: var(--aura-text);
    line-height: 1.2;
}

.aura-hero-sub {
    margin: 0.3rem 0 0 0;
    color: var(--aura-muted);
    font-size: 0.95rem;
    line-height: 1.45;
}

.aura-page-header {
    background: linear-gradient(135deg, rgba(18, 10, 46, 0.88) 0%, rgba(12, 6, 32, 0.92) 100%);
    border: 1px solid var(--aura-border);
    border-radius: 18px;
    padding: 1.2rem 1.45rem;
    margin-bottom: 1.1rem;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.34);
}

.aura-kicker {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--aura-orchid);
    background: rgba(139, 92, 246, 0.16);
    border: 1px solid rgba(192, 132, 252, 0.4);
    border-radius: 999px;
    padding: 0.18rem 0.62rem;
    margin-bottom: 0.45rem;
}

/* Explanation Panel */
.aura-explain-card {
    background: linear-gradient(145deg, rgba(18, 10, 46, 0.92) 0%, rgba(10, 5, 28, 0.95) 100%);
    border: 1px solid var(--aura-border);
    border-left: 3px solid var(--aura-accent);
    border-radius: 16px;
    padding: 1.15rem 1.35rem;
    margin: 0.85rem 0 1.15rem 0;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.34);
}

.aura-explain-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--aura-orchid);
    margin: 0 0 0.4rem 0;
}

.aura-explain-summary {
    color: var(--aura-text);
    font-size: 0.93rem;
    line-height: 1.5;
    margin: 0 0 0.75rem 0;
}

.aura-explain-steps {
    margin: 0 0 0.8rem 1.15rem;
    padding: 0;
    color: var(--aura-muted);
    font-size: 0.89rem;
    line-height: 1.5;
}

.aura-explain-steps li { margin-bottom: 0.22rem; }

.aura-explain-meta {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 0.65rem;
    padding-top: 0.7rem;
    border-top: 1px solid rgba(139, 92, 246, 0.25);
}

.aura-meta-chip {
    background: rgba(8, 4, 24, 0.72);
    border: 1px solid var(--aura-border);
    border-radius: 10px;
    padding: 0.5rem 0.7rem;
    font-size: 0.82rem;
    color: var(--aura-muted);
}

.aura-meta-chip strong {
    display: block;
    color: var(--aura-orchid);
    font-size: 0.73rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 0.15rem;
}

/* Pill badges */
.aura-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid var(--aura-border);
    background: rgba(18, 10, 46, 0.85);
    color: var(--aura-text);
}

.aura-pill-violet {
    background: rgba(139, 92, 246, 0.18);
    border-color: rgba(192, 132, 252, 0.52);
    color: #DDD6FE;
}

.aura-pill-orchid {
    background: rgba(192, 132, 252, 0.15);
    border-color: rgba(192, 132, 252, 0.45);
    color: #C084FC;
}

.aura-pill-success {
    background: rgba(52, 211, 153, 0.14);
    border-color: rgba(52, 211, 153, 0.48);
    color: #34D399;
}

.aura-pill-warn {
    background: rgba(251, 191, 36, 0.14);
    border-color: rgba(251, 191, 36, 0.45);
    color: #FBBF24;
}

.aura-pill-danger {
    background: rgba(251, 113, 133, 0.14);
    border-color: rgba(251, 113, 133, 0.45);
    color: #FB7185;
}

/* Metrics, Buttons, Panels, Inputs, Chat */
[data-testid="stMetric"] {
    background: var(--aura-panel) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 14px !important;
    padding: 0.85rem 1rem !important;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
}

[data-testid="stMetricLabel"] p {
    color: var(--aura-muted) !important;
    font-size: 0.8rem !important;
}

[data-testid="stMetricValue"] {
    color: var(--aura-orchid) !important;
    font-family: 'Space Grotesk', sans-serif !important;
}

.stButton > button, .stFormSubmitButton > button {
    background: rgba(18, 10, 46, 0.9) !important;
    color: var(--aura-text) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease !important;
}

.stButton > button:hover, .stFormSubmitButton > button:hover {
    border-color: var(--aura-orchid) !important;
    color: var(--aura-orchid) !important;
    box-shadow: 0 0 16px rgba(139, 92, 246, 0.28) !important;
    transform: translateY(-1px);
}

.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%) !important;
    color: #F5F0FF !important;
    border: 1px solid rgba(192, 132, 252, 0.55) !important;
}

[data-testid="stForm"],
[data-testid="stExpander"],
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(18, 10, 46, 0.78) !important;
    border-color: var(--aura-border) !important;
    border-radius: 16px !important;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-baseweb="select"] > div {
    background-color: #0c0620 !important;
    border-color: var(--aura-border) !important;
    border-radius: 10px !important;
    color: var(--aura-text) !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--aura-border) !important;
    border-radius: 12px !important;
}

[data-testid="stChatMessage"] {
    background: var(--aura-panel) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 16px !important;
    padding: 0.95rem 1.15rem !important;
    margin-bottom: 0.75rem !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
}

[data-testid="stChatInput"] {
    background: rgba(18, 10, 46, 0.92) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 16px !important;
}

[data-testid="stChatInput"] button {
    background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%) !important;
    color: #F5F0FF !important;
    border-radius: 10px !important;
}

/* Full-width flush Footer */
.st-key-aura_footer {
    position: relative;
    width: 100% !important;
    margin-top: 40px;
    margin-bottom: 0 !important;
    border-radius: 0 !important;
    background: rgba(10, 5, 30, 0.92);
    padding: 40px 48px 20px 48px;
    box-sizing: border-box;
}

.st-key-aura_footer::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, #8B5CF6, #F26A1B, #8B5CF6, transparent);
}

.st-key-aura_footer [data-testid="stPageLink-NavLink"] {
    padding: 0 !important;
    margin-bottom: 10px !important;
    background: transparent !important;
    border: none !important;
    min-height: 0 !important;
    justify-content: flex-start !important;
}

.st-key-aura_footer [data-testid="stPageLink-NavLink"] p {
    font-size: 13px !important;
    color: #B7A8E6 !important;
    margin: 0 !important;
}

.st-key-aura_footer [data-testid="stPageLink-NavLink"]:hover p {
    color: #F5F0FF !important;
}

.aura-footer-heading {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: #8B5CF6;
    margin: 0 0 12px 0;
}

.aura-footer-link {
    display: block;
    font-size: 13px;
    color: #B7A8E6 !important;
    text-decoration: none;
    margin-bottom: 10px;
}

.aura-footer-link:hover {
    color: #F5F0FF !important;
}

.aura-footer-chip {
    display: inline-block;
    font-size: 11px;
    color: #C9B8FF;
    border: 1px solid rgba(139, 92, 246, 0.35);
    border-radius: 999px;
    padding: 3px 10px;
}

.aura-footer-bottom {
    margin-top: 22px;
    padding-top: 14px;
    border-top: 1px solid rgba(139, 92, 246, 0.2);
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
    color: #8B7FB5;
}
</style>
"""


@st.cache_data(show_spinner=False)
def _get_shared_css() -> str:
    """Return cached shared CSS string once per process."""
    return _SHARED_CSS


def inject_luminous_theme() -> None:
    """Inject the dark purple AURA CSS design system and hide the sidebar."""
    st.markdown(_get_shared_css(), unsafe_allow_html=True)
