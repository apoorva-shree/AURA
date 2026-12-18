"""Luminous Intelligence design tokens and modular CSS injection for Streamlit."""

from __future__ import annotations

import streamlit as st

PALETTE: dict[str, str] = {
    "bg_primary": "#07130F",
    "bg_secondary": "#0C1E17",
    "bg_card": "#10271D",
    "bg_card_elevated": "#143125",
    "accent_lime": "#B6FF65",
    "accent_emerald": "#65DDA0",
    "text_primary": "#F2F7F0",
    "text_secondary": "#9BAFA1",
    "border": "#244333",
    "border_glow": "rgba(182, 255, 101, 0.35)",
    "danger": "#FB7185",
    "warning": "#FBBF24",
}

_LUMINOUS_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --aura-bg: #07130F;
    --aura-bg-2: #0C1E17;
    --aura-card: #10271D;
    --aura-card-2: #143125;
    --aura-lime: #B6FF65;
    --aura-emerald: #65DDA0;
    --aura-text: #F2F7F0;
    --aura-muted: #9BAFA1;
    --aura-border: #244333;
}

@keyframes auraAmbientPulse {
    0%, 100% { opacity: 0.85; transform: scale(1); }
    50% { opacity: 1; transform: scale(1.03); }
}

@keyframes auraFireflyFloat {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-4px); }
}

@keyframes auraGlowPulse {
    0%, 100% { box-shadow: 0 0 12px rgba(182, 255, 101, 0.22); }
    50% { box-shadow: 0 0 22px rgba(182, 255, 101, 0.48); }
}

@keyframes auraFadeIn {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0px); }
}

/* Global canvas with subtle ambient forest-lime lighting */
html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--aura-bg) !important;
    color: var(--aura-text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

[data-testid="stAppViewContainer"]::before {
    content: "";
    position: fixed;
    top: -18%;
    right: -8%;
    width: 520px;
    height: 520px;
    background: radial-gradient(circle, rgba(182, 255, 101, 0.08) 0%, rgba(101, 221, 160, 0.04) 40%, transparent 72%);
    pointer-events: none;
    z-index: 0;
    animation: auraAmbientPulse 9s ease-in-out infinite;
}

[data-testid="stHeader"] {
    background: rgba(7, 19, 15, 0.72) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(36, 67, 51, 0.45);
}

.main .block-container {
    padding-top: 1.6rem;
    padding-bottom: 3rem;
    max-width: 1200px;
    animation: auraFadeIn 0.35s ease-out;
}

h1, h2, h3, .aura-display-font {
    font-family: 'Space Grotesk', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
    color: var(--aura-text) !important;
}

code, pre {
    font-family: 'JetBrains Mono', monospace !important;
}

/* Hide Streamlit's unstyled default multipage list so custom AURA nav shines */
[data-testid="stSidebarNav"] {
    display: none !important;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #091913 0%, #07130F 100%) !important;
    border-right: 1px solid var(--aura-border) !important;
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.1rem;
}

/* Navigation links inside custom sidebar */
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
    background: rgba(16, 39, 29, 0.45);
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 0.55rem 0.85rem;
    margin-bottom: 0.32rem;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {
    background: rgba(20, 49, 37, 0.9);
    border-color: rgba(101, 221, 160, 0.4);
    transform: translateX(3px);
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: linear-gradient(90deg, rgba(182, 255, 101, 0.16) 0%, rgba(101, 221, 160, 0.08) 100%);
    border-color: rgba(182, 255, 101, 0.55);
    box-shadow: 0 0 16px rgba(182, 255, 101, 0.14);
}

[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {
    font-weight: 500;
    font-size: 0.92rem;
    color: var(--aura-text);
}

/* Hero & Page Header */
.aura-hero {
    background: linear-gradient(135deg, rgba(16, 39, 29, 0.92) 0%, rgba(12, 30, 23, 0.88) 65%, rgba(22, 56, 40, 0.72) 100%);
    border: 1px solid rgba(101, 221, 160, 0.28);
    border-radius: 20px;
    padding: 1.65rem 1.85rem;
    margin-bottom: 1.35rem;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(182, 255, 101, 0.12);
    backdrop-filter: blur(14px);
    position: relative;
    overflow: hidden;
}

.aura-hero::after {
    content: "";
    position: absolute;
    top: -40px;
    right: -40px;
    width: 190px;
    height: 190px;
    background: radial-gradient(circle, rgba(182, 255, 101, 0.14), transparent 70%);
    pointer-events: none;
}

.aura-hero-row {
    display: flex;
    align-items: center;
    gap: 1.15rem;
    flex-wrap: wrap;
}

.aura-mascot-wrap {
    width: 60px;
    height: 60px;
    border-radius: 16px;
    background: rgba(7, 19, 15, 0.75);
    border: 1px solid rgba(182, 255, 101, 0.38);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    animation: auraFireflyFloat 4.5s ease-in-out infinite, auraGlowPulse 4s ease-in-out infinite;
}

.aura-hero-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.75rem;
    font-weight: 700;
    margin: 0;
    color: var(--aura-text);
    line-height: 1.2;
}

.aura-hero-sub {
    margin: 0.35rem 0 0 0;
    color: var(--aura-muted);
    font-size: 0.98rem;
    line-height: 1.45;
}

.aura-page-header {
    background: linear-gradient(135deg, rgba(16, 39, 29, 0.85) 0%, rgba(12, 30, 23, 0.9) 100%);
    border: 1px solid var(--aura-border);
    border-radius: 18px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
}

.aura-kicker {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--aura-lime);
    background: rgba(182, 255, 101, 0.1);
    border: 1px solid rgba(182, 255, 101, 0.28);
    border-radius: 999px;
    padding: 0.18rem 0.62rem;
    margin-bottom: 0.5rem;
}

/* Reusable cards */
.aura-card {
    background: rgba(16, 39, 29, 0.82);
    border: 1px solid var(--aura-border);
    border-radius: 16px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 0.9rem;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.24);
    transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
}

.aura-card:hover {
    border-color: rgba(101, 221, 160, 0.48);
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.32);
}

.aura-explain-card {
    background: linear-gradient(145deg, rgba(16, 39, 29, 0.92) 0%, rgba(11, 28, 21, 0.94) 100%);
    border: 1px solid rgba(101, 221, 160, 0.35);
    border-left: 3px solid var(--aura-lime);
    border-radius: 16px;
    padding: 1.15rem 1.35rem;
    margin: 0.85rem 0 1.15rem 0;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
    animation: auraFadeIn 0.28s ease-out;
}

.aura-explain-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--aura-lime);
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
    border-top: 1px solid rgba(36, 67, 51, 0.75);
}

.aura-meta-chip {
    background: rgba(7, 19, 15, 0.65);
    border: 1px solid var(--aura-border);
    border-radius: 10px;
    padding: 0.5rem 0.7rem;
    font-size: 0.82rem;
    color: var(--aura-muted);
}

.aura-meta-chip strong {
    display: block;
    color: var(--aura-emerald);
    font-size: 0.73rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 0.15rem;
}

/* Pill badges */
.aura-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    border: 1px solid var(--aura-border);
    background: rgba(16, 39, 29, 0.8);
    color: var(--aura-text);
}

.aura-pill-lime {
    background: rgba(182, 255, 101, 0.12);
    border-color: rgba(182, 255, 101, 0.45);
    color: var(--aura-lime);
}

.aura-pill-emerald {
    background: rgba(101, 221, 160, 0.12);
    border-color: rgba(101, 221, 160, 0.42);
    color: var(--aura-emerald);
}

.aura-pill-warn {
    background: rgba(251, 191, 36, 0.12);
    border-color: rgba(251, 191, 36, 0.42);
    color: #FBBF24;
}

.aura-pill-danger {
    background: rgba(251, 113, 133, 0.12);
    border-color: rgba(251, 113, 133, 0.42);
    color: #FB7185;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: rgba(16, 39, 29, 0.85) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 14px !important;
    padding: 0.85rem 1rem !important;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.2);
    transition: border-color 0.2s ease, transform 0.2s ease;
}

[data-testid="stMetric"]:hover {
    border-color: rgba(182, 255, 101, 0.45) !important;
    transform: translateY(-2px);
}

[data-testid="stMetricLabel"] p {
    color: var(--aura-muted) !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
}

[data-testid="stMetricValue"] {
    color: var(--aura-lime) !important;
    font-family: 'Space Grotesk', sans-serif !important;
}

/* Buttons */
.stButton > button, .stFormSubmitButton > button {
    background: linear-gradient(135deg, #143125 0%, #10271D 100%) !important;
    color: var(--aura-text) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}

.stButton > button:hover, .stFormSubmitButton > button:hover {
    border-color: var(--aura-lime) !important;
    color: var(--aura-lime) !important;
    box-shadow: 0 0 16px rgba(182, 255, 101, 0.18) !important;
    transform: translateY(-1px);
}

.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #B6FF65 0%, #65DDA0 100%) !important;
    color: #07130F !important;
    border: none !important;
}

.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
    color: #07130F !important;
    box-shadow: 0 0 22px rgba(182, 255, 101, 0.4) !important;
}

/* Inputs, Selectboxes, Forms, Expanders */
[data-testid="stForm"], [data-testid="stExpander"] {
    background: rgba(16, 39, 29, 0.72) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 16px !important;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-baseweb="select"] > div {
    background-color: #0C1E17 !important;
    border-color: var(--aura-border) !important;
    border-radius: 10px !important;
    color: var(--aura-text) !important;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background: rgba(16, 39, 29, 0.76) !important;
    border: 1px solid var(--aura-border) !important;
    border-radius: 16px !important;
    padding: 0.95rem 1.15rem !important;
    margin-bottom: 0.75rem !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.22);
    animation: auraFadeIn 0.25s ease-out;
}

[data-testid="stChatInput"] {
    background: rgba(12, 30, 23, 0.94) !important;
    border: 1px solid rgba(101, 221, 160, 0.35) !important;
    border-radius: 16px !important;
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.35);
}

[data-testid="stChatInput"]:focus-within {
    border-color: var(--aura-lime) !important;
    box-shadow: 0 0 18px rgba(182, 255, 101, 0.24) !important;
}

[data-testid="stChatInput"] button {
    background: linear-gradient(135deg, #B6FF65 0%, #65DDA0 100%) !important;
    color: #07130F !important;
    border-radius: 10px !important;
}

/* Responsive adjustments */
@media (max-width: 900px) {
    .main .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }
    .aura-hero {
        padding: 1.15rem 1.15rem;
    }
    .aura-hero-title {
        font-size: 1.38rem;
    }
}
</style>
"""


def inject_luminous_theme() -> None:
    """Inject the Luminous Intelligence CSS design system into the active page."""
    st.markdown(_LUMINOUS_CSS, unsafe_allow_html=True)
