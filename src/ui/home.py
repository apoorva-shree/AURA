"""AURA Home Page styling, cached animated hero, and clickable navigation cards."""

from __future__ import annotations

import html
from dataclasses import dataclass

import streamlit as st
import streamlit.components.v1 as components


@dataclass(frozen=True)
class HomeCardSpec:
    key: str
    title: str
    description: str
    color: str
    fill: str
    glow_35: str
    badge_bg: str
    target_page: str
    icon_svg: str


HOME_CARDS: tuple[HomeCardSpec, ...] = (
    HomeCardSpec(
        key="card_chat",
        title="AURA Chat",
        description="Ask in plain words",
        color="#8B5CF6",
        fill="rgba(30,12,70,.88)",
        glow_35="rgba(139,92,246,.35)",
        badge_bg="rgba(139,92,246,.25)",
        target_page="pages/0_AURA_Chat.py",
        icon_svg='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#DDD6FE" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>',
    ),
    HomeCardSpec(
        key="card_planner",
        title="Task Planner",
        description="Optimized schedules",
        color="#2F5BFF",
        fill="rgba(8,16,60,.90)",
        glow_35="rgba(47,91,255,.35)",
        badge_bg="rgba(47,91,255,.25)",
        target_page="pages/1_Task_Planner.py",
        icon_svg='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#BFDBFE" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    ),
    HomeCardSpec(
        key="card_playground",
        title="AI Playground",
        description="Search and puzzles",
        color="#F26A1B",
        fill="rgba(50,20,4,.90)",
        glow_35="rgba(242,106,27,.35)",
        badge_bg="rgba(242,106,27,.25)",
        target_page="pages/2_AI_Playground.py",
        icon_svg='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#FED7AA" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8.2 7.5 10.8 15.8M15.8 7.5 13.2 15.8M8.5 6h7"/></svg>',
    ),
    HomeCardSpec(
        key="card_prob",
        title="Probabilistic",
        description="Bayes, GMM, HMM",
        color="#6D28D9",
        fill="rgba(24,8,60,.90)",
        glow_35="rgba(109,40,217,.35)",
        badge_bg="rgba(109,40,217,.25)",
        target_page="pages/3_Probabilistic.py",
        icon_svg='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#DDD6FE" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 18c3 0 4-11 9-11s6 11 9 11"/><line x1="3" y1="20" x2="21" y2="20"/></svg>',
    ),
    HomeCardSpec(
        key="card_memory",
        title="Memory",
        description="Consent-gated prefs",
        color="#C084FC",
        fill="rgba(40,14,70,.88)",
        glow_35="rgba(192,132,252,.35)",
        badge_bg="rgba(192,132,252,.25)",
        target_page="pages/4_Memory.py",
        icon_svg='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#F3E8FF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a4 4 0 0 0-4 4v1a3 3 0 0 0-2 5.2A3.5 3.5 0 0 0 8 18h1v3h6v-3h1a3.5 3.5 0 0 0 2-5.8A3 3 0 0 0 16 7V6a4 4 0 0 0-4-4z"/></svg>',
    ),
)


@st.cache_data(show_spinner=False)
def _build_home_css() -> str:
    """Build and cache Home CSS once."""
    card_rules = []
    for card in HOME_CARDS:
        card_rules.append(
            f".st-key-{card.key}{{position:relative !important;border-radius:20px;cursor:pointer;}}"
            f".st-key-{card.key} [data-testid='stVerticalBlock']{{position:relative !important;gap:0 !important;}}"
            f".st-key-{card.key} .stElementContainer:first-child{{pointer-events:none !important;}}"
            f".st-key-{card.key} .stElementContainer:last-child{{position:absolute !important;inset:0 !important;width:100% !important;height:100% !important;z-index:5 !important;margin:0 !important;}}"
            f".st-key-{card.key} .aura-hcard{{pointer-events:none !important;border-radius:20px;border:1.5px solid {card.color};background:{card.fill};padding:20px;text-align:center;box-shadow:0 0 16px {card.color},0 0 36px {card.glow_35};transition:transform .25s ease,box-shadow .25s ease;will-change:transform;}}"
            f".st-key-{card.key}:hover .aura-hcard{{transform:translateY(-6px);box-shadow:0 0 22px {card.color},0 0 50px {card.glow_35};}}"
            f".st-key-{card.key} [data-testid='stButton']{{width:100% !important;height:100% !important;margin:0 !important;}}"
            f".st-key-{card.key} [data-testid='stButton']>button{{width:100% !important;height:100% !important;min-height:100% !important;opacity:0 !important;background:transparent !important;border:none !important;cursor:pointer !important;box-shadow:none !important;padding:0 !important;}}"
        )

    return (
        "<style>"
        "html,body,[data-testid='stAppViewContainer']{background-color:#02010a !important;}"
        "[data-testid='stAppViewContainer']::before{display:none !important;}"
        "[data-testid='stHeader']{background:transparent !important;border-bottom:none !important;height:0.5rem !important;}"
        ".main .block-container{padding-top:0.5rem !important;padding-bottom:2rem !important;max-width:1080px !important;}"
        ".aura-home-cards-wrap{margin-top:16px;position:relative;z-index:4;}"
        ".aura-hcard-badge{width:44px;height:44px;border-radius:13px;margin:0 auto 12px auto;display:flex;align-items:center;justify-content:center;}"
        ".aura-hcard-title{font-size:15px;font-weight:500;color:#F5F0FF;margin:0 0 4px 0;line-height:1.25;}"
        ".aura-hcard-desc{font-size:12px;color:#B7A8E6;margin:0;line-height:1.35;}"
        + "".join(card_rules)
        + "</style>"
    )


def inject_home_css() -> None:
    """Inject near-black Home page styling and full-card clickable button overlay CSS."""
    st.markdown(_build_home_css(), unsafe_allow_html=True)


_HERO_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: #02010a;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 460px;
    background: #02010a;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }
  canvas#streaks {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    z-index: 1;
  }
  .center {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 0 18px;
  }
  .pill {
    display: inline-block;
    padding: 5px 14px;
    border-radius: 999px;
    border: 1px solid rgba(167, 139, 250, 0.55);
    background: rgba(88, 28, 135, 0.35);
    color: #C9B8FF;
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.4px;
    margin-bottom: 20px;
  }
  @keyframes floaty {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-9px); }
  }
  @keyframes blink {
    0%, 44%, 48%, 94%, 98%, 100% { transform: scaleY(1); }
    46%, 96% { transform: scaleY(0.08); }
  }
  .mascot {
    position: relative;
    width: 170px;
    height: 150px;
    border-radius: 34% 34% 38% 38% / 32% 32% 40% 40%;
    background: radial-gradient(ellipse at 32% 22%, #c3a2ff 0%, #6f3cf5 36%, #2c0f8f 76%, #1a0a60 100%);
    border: 1.5px solid rgba(205, 180, 255, .75);
    box-shadow:
      0 0 70px 10px rgba(130, 70, 255, .6),
      inset 0 0 26px rgba(215, 190, 255, .6),
      inset 0 -16px 30px rgba(20, 5, 80, .85);
    animation: floaty 4s ease-in-out infinite;
    will-change: transform;
    margin-bottom: 22px;
  }
  .gloss {
    position: absolute;
    top: 14px;
    left: 20px;
    width: 54px;
    height: 24px;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.34);
    transform: rotate(-20deg);
    pointer-events: none;
  }
  .eyes {
    position: absolute;
    top: 46px;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    gap: 28px;
  }
  .eye-wrap {
    width: 28px;
    height: 40px;
    animation: blink 6.5s ease-in-out infinite;
    transform-origin: center;
    will-change: transform;
  }
  .eye {
    position: relative;
    width: 28px;
    height: 40px;
    border-radius: 50%;
    background: radial-gradient(circle at 45% 38%, #1e1345 0%, #09041c 68%, #03010a 100%);
    box-shadow: inset 0 2px 5px rgba(195, 162, 255, 0.25);
  }
  .eye-wrap.left .eye { transform: rotate(12deg); }
  .eye-wrap.right .eye { transform: rotate(-12deg); }
  .shine {
    position: absolute;
    top: 7px;
    left: 7px;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #FFFFFF;
    opacity: 0.92;
  }
  .smile {
    position: absolute;
    bottom: 28px;
    left: 50%;
    transform: translateX(-50%);
    width: 26px;
    height: 12px;
    border-bottom: 2.5px solid #E3D4FF;
    border-radius: 0 0 20px 20px;
  }
  .title {
    font-size: 46px;
    font-weight: 500;
    letter-spacing: 6px;
    color: #F5F0FF;
    line-height: 1.05;
    margin-bottom: 10px;
    padding-left: 6px;
  }
  .subtitle {
    font-size: 14px;
    color: #C4B8EC;
    max-width: 400px;
    line-height: 1.45;
  }
  @media (prefers-reduced-motion: reduce) {
    .mascot, .eye-wrap { animation: none !important; }
  }
</style>
</head>
<body>
<div class="stage" id="stage">
  <canvas id="streaks"></canvas>
  <div class="center">
    <div class="pill">Classical AI, verified</div>
    <div class="mascot">
      <div class="gloss"></div>
      <div class="eyes">
        <div class="eye-wrap left"><div class="eye"><div class="shine"></div></div></div>
        <div class="eye-wrap right"><div class="eye"><div class="shine"></div></div></div>
      </div>
      <div class="smile"></div>
    </div>
    <div class="title">AURA</div>
    <div class="subtitle">Search, schedule, solve and reason, with every answer checked.</div>
  </div>
</div>
<script>
(function () {
  const stage = document.getElementById('stage');
  const canvas = document.getElementById('streaks');
  const ctx = canvas.getContext('2d');
  let cssW = 0, cssH = 0;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    cssW = Math.max(2, Math.floor(rect.width));
    cssH = Math.max(2, Math.floor(rect.height));
    // Half-resolution backing store with forced DPR=1
    canvas.width = Math.max(1, Math.floor(cssW * 0.5));
    canvas.height = Math.max(1, Math.floor(cssH * 0.5));
    ctx.setTransform(0.5, 0, 0, 0.5, 0, 0);
  }
  resize();
  window.addEventListener('resize', resize);

  const BUNDLES = [
    { cyRatio: 0.20, amp: 50, S: 92,  f1: 0.0056, f2: 0.0115, sp: 0.00032, ph: 0.4, bright: 0.70,
      cols: ['rgba(40,90,255,1)', 'rgba(120,60,255,1)', 'rgba(255,60,150,1)', 'rgba(255,150,60,1)'] },
    { cyRatio: 0.45, amp: 60, S: 110, f1: 0.0063, f2: 0.0132, sp: 0.00038, ph: 2.2, bright: 1.00,
      cols: ['rgba(120,60,255,1)', 'rgba(255,60,150,1)', 'rgba(40,90,255,1)', 'rgba(255,150,60,1)'] },
    { cyRatio: 0.74, amp: 52, S: 96,  f1: 0.0060, f2: 0.0126, sp: 0.00035, ph: 4.3, bright: 0.75,
      cols: ['rgba(255,60,150,1)', 'rgba(255,150,60,1)', 'rgba(120,60,255,1)', 'rgba(40,90,255,1)'] }
  ];

  let linesPerBundle = 16;
  const FRAME_INTERVAL = 1000 / 24;
  let lastFrame = 0;
  let rafId = null;
  let isVisible = true;
  let permanentlyStopped = false;
  let frameCount = 0;
  let frameCostAccum = 0;

  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function renderFrame(t) {
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;
    ctx.fillStyle = '#02010a';
    ctx.fillRect(0, 0, cssW, cssH);

    ctx.globalCompositeOperation = 'lighter';
    ctx.lineWidth = 1.2;

    for (let b = 0; b < BUNDLES.length; b++) {
      const bd = BUNDLES[b];
      const cy = cssH * bd.cyRatio;
      const grad = ctx.createLinearGradient(0, 0, cssW, 0);
      grad.addColorStop(0.00, 'rgba(0,0,0,0)');
      grad.addColorStop(0.18, bd.cols[0]);
      grad.addColorStop(0.42, bd.cols[1]);
      grad.addColorStop(0.66, bd.cols[2]);
      grad.addColorStop(0.84, bd.cols[3]);
      grad.addColorStop(1.00, 'rgba(0,0,0,0)');
      ctx.strokeStyle = grad;
      ctx.globalAlpha = 0.28 * bd.bright;

      for (let i = 0; i < linesPerBundle; i++) {
        const u = linesPerBundle > 1 ? -1 + (2 * i) / (linesPerBundle - 1) : 0;
        ctx.beginPath();
        for (let x = 0; x <= cssW + 14; x += 14) {
          const y = cy
            + Math.sin(x * bd.f1 + t * bd.sp + bd.ph) * bd.amp
            + Math.sin(x * bd.f2 - t * bd.sp * 1.5) * bd.amp * 0.4
            + u * bd.S * (0.15 + 0.85 * Math.abs(Math.sin(x * 0.006 + bd.ph + t * 0.0003)));
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    }
  }

  function tick(now) {
    if (permanentlyStopped || document.hidden || !isVisible) {
      rafId = null;
      return;
    }
    rafId = requestAnimationFrame(tick);
    if (now - lastFrame < FRAME_INTERVAL) return;
    lastFrame = now;

    const t0 = performance.now();
    renderFrame(now);
    frameCostAccum += (performance.now() - t0);
    frameCount += 1;

    if (frameCount >= 30) {
      const avg = frameCostAccum / frameCount;
      frameCount = 0;
      frameCostAccum = 0;
      if (avg > 28) {
        if (linesPerBundle > 6) {
          linesPerBundle = Math.max(6, Math.floor(linesPerBundle / 2));
        } else {
          permanentlyStopped = true;
          if (rafId !== null) cancelAnimationFrame(rafId);
          rafId = null;
          renderFrame(now);
        }
      }
    }
  }

  function startLoop() {
    if (reducedMotion || permanentlyStopped || document.hidden || !isVisible) return;
    if (rafId === null) rafId = requestAnimationFrame(tick);
  }

  function stopLoop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) stopLoop();
    else startLoop();
  });

  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(function (entries) {
      isVisible = entries[0] ? entries[0].isIntersecting : true;
      if (isVisible) startLoop();
      else stopLoop();
    }, { threshold: 0.05 });
    io.observe(stage);
  }

  renderFrame(0);
  startLoop();
})();
</script>
</body>
</html>
"""


@st.cache_data(show_spinner=False)
def _get_hero_html() -> str:
    """Return cached hero HTML once."""
    return _HERO_HTML


def render_home_hero() -> None:
    """Render the self-contained animated AURA hero."""
    components.html(_get_hero_html(), height=460, scrolling=False)


@st.cache_data(show_spinner=False)
def _build_card_html(card: HomeCardSpec) -> str:
    """Build and cache HTML markup for a Home navigation card."""
    return (
        f'<div class="aura-hcard">'
        f'<div class="aura-hcard-badge" style="border:1.5px solid {card.color};background:{card.badge_bg};box-shadow:0 0 14px {card.glow_35};">'
        f"{card.icon_svg}"
        f"</div>"
        f'<div class="aura-hcard-title">{html.escape(card.title)}</div>'
        f'<div class="aura-hcard-desc">{html.escape(card.description)}</div>'
        f"</div>"
    )


def _render_home_card(card: HomeCardSpec) -> None:
    """Render a glowing whole-card clickable target navigating via st.switch_page."""
    with st.container(key=card.key):
        st.markdown(_build_card_html(card), unsafe_allow_html=True)
        if st.button(" ", key=f"nav_{card.key}", use_container_width=True):
            st.switch_page(card.target_page)


def render_home_cards() -> None:
    """Render the 3 + 2 grid of clickable navigation cards below the hero."""
    st.markdown('<div class="aura-home-cards-wrap">', unsafe_allow_html=True)
    row1 = st.columns(3, gap="medium")
    for col, card in zip(row1, HOME_CARDS[:3]):
        with col:
            _render_home_card(card)

    st.markdown('<div style="height:16px;"></div>', unsafe_allow_html=True)
    row2 = st.columns([0.5, 1, 1, 0.5], gap="medium")
    with row2[1]:
        _render_home_card(HOME_CARDS[3])
    with row2[2]:
        _render_home_card(HOME_CARDS[4])
    st.markdown("</div>", unsafe_allow_html=True)
