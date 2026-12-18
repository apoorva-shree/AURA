"""AURA Dark Purple Theme & shared CSS injection (sidebar completely hidden)."""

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
    "success": "#22C55E",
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

@keyframes auraAmbientGlow {
    0%, 100% { opacity: 0.75; }
    50% { opacity: 1; }
}

/* Completely remove Streamlit sidebar & collapse controls */
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stSidebarNav"] {
    display: none !important;
    width: 0 !important;
}

/* Global canvas */
html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--aura-bg) !important;
    color: var(--aura-text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

[data-testid="stAppViewContainer"]::before {
    content: "";
    position: fixed;
    top: -15%;
    right: -10%;
    width: 520px;
    height: 520px;
    background: radial-gradient(circle, rgba(139, 92, 246, 0.14) 0%, rgba(109, 40, 217, 0.06) 45%, transparent 72%);
    pointer-events: none;
    z-index: 0;
    animation: auraAmbientGlow 8s ease-in-out infinite;
}

[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
    height: 0.5rem !important;
}

.main .block-container {
    padding-top: 0.6rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1180px !important;
    animation: auraFadeIn 0.3s ease-out;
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

/* Sticky Top Navigation Bar (solid surface, no backdrop-filter) */
.st-key-aura_topnav {
    position: sticky;
    top: 0;
    z-index: 999;
    background: rgba(8, 4, 24, 0.95);
    border: 1px solid rgba(139, 92, 246, 0.35);
    border-radius: 16px;
    padding: 0.45rem 0.9rem;
    margin-bottom: 1.1rem;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
}

.st-key-aura_topnav [data-testid="stPageLink-NavLink"] {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 999px;
    padding: 0.35rem 0.65rem;
    justify-content: center;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.st-key-aura_topnav [data-testid="stPageLink-NavLink"]:hover {
    background: rgba(139, 92, 246, 0.16);
    border-color: rgba(192, 132, 252, 0.4);
}

.st-key-aura_topnav [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: rgba(139, 92, 246, 0.26) !important;
    border: 1px solid rgba(192, 132, 252, 0.65) !important;
    box-shadow: 0 0 16px rgba(139, 92, 246, 0.42);
}

.st-key-aura_topnav [data-testid="stPageLink-NavLink"] p {
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    color: var(--aura-text) !important;
    white-space: nowrap;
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
    background: radial-gradient(ellipse at 32% 22%, #c3a2ff 0%, #6f3cf5 45%, #2c0f8f 85%, #1a0a60 100%);
    border: 1.5px solid rgba(205, 180, 255, 0.72);
    box-shadow: 0 0 24px rgba(139, 92, 246, 0.45), inset 0 0 14px rgba(215, 190, 255, 0.45);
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

.aura-explain-steps li {
    margin-bottom: 0.22rem;
}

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

/* Pill badges (green strictly reserved for genuine validated/success status) */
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
    background: rgba(34, 197, 94, 0.14);
    border-color: rgba(34, 197, 94, 0.48);
    color: #4ADE80;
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

/* Metrics */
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

/* Buttons */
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

.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
    box-shadow: 0 0 24px rgba(139, 92, 246, 0.45) !important;
}

/* Panels, Expanders, Containers, Inputs, Tables */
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

/* Chat bubbles & input */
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

[data-testid="stChatInput"]:focus-within {
    border-color: var(--aura-orchid) !important;
    box-shadow: 0 0 18px rgba(139, 92, 246, 0.3) !important;
}

[data-testid="stChatInput"] button {
    background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%) !important;
    color: #F5F0FF !important;
    border-radius: 10px !important;
}

/* Footer */
.st-key-aura_footer {
    margin-top: 2.5rem;
    padding-top: 1.25rem;
    border-top: 1px solid rgba(139, 92, 246, 0.35);
    background: rgba(8, 4, 24, 0.65);
    border-radius: 16px;
    padding: 1.25rem 1.25rem 0.9rem 1.25rem;
}

.st-key-aura_footer [data-testid="stPageLink-NavLink"] {
    padding: 0.12rem 0.25rem !important;
    background: transparent !important;
    border: none !important;
}

.st-key-aura_footer [data-testid="stPageLink-NavLink"] p {
    font-size: 0.84rem !important;
    color: var(--aura-muted) !important;
}

.st-key-aura_footer [data-testid="stPageLink-NavLink"]:hover p {
    color: var(--aura-orchid) !important;
}

@media (max-width: 900px) {
    .main .block-container {
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
    .aura-hero-title {
        font-size: 1.35rem;
    }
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
