"""
Zippto Night Owl — Premium Light Business Intelligence Platform
Featuring:
  - Soft off-white canvas with subtle lavender & blush ambient gradients
  - White glassmorphism cards, deep crimson accents, Lucide SVG icons
  - 5-menu pill navigation (Overview, Trends, Free Delivery Test, Forecast & Insights, Ask Data)
  - Enhanced City Comparison & searchable, exportable Store Drill-Down tables
  - Intelligent, data-grounded, context-aware conversational AI Ask Data analyst

All original dataset values, filters, and unit-economics calculations are preserved verbatim.
"""

from __future__ import annotations

import html
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ask_data_engine import (
    BAND_ORDER,
    CITIES,
    GROSS_MARGIN_RATE,
    LAUNCH_WEEK,
    NIGHT_BANDS,
    NIGHT_STORE_COST,
    PACKAGING_COST,
    ask_business_analyst,
    fmt_inr,
    get_openai_api_key,
    init_context,
)

# ---------------------------------------------------------------------------
# Page Configuration (no emoji icon — crisp geometric SVG favicon)
# ---------------------------------------------------------------------------
FAVICON_SVG = (
    "data:image/svg+xml,"
    + urllib.parse.quote(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="8" fill="#e11d48"/>'
        '<path d="M21 17a6 6 0 1 1-6-6 4.8 4.8 0 0 0 6 6z" fill="white"/></svg>'
    )
)

st.set_page_config(
    page_title="Zippto Night Owl — Analytics Platform",
    page_icon=FAVICON_SVG,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Constants (preserved identically from original app)
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent / "data"
GROUP_LABELS = {"free_delivery": "Free Delivery", "control": "Paid Fee"}
LABEL_TO_GROUP = {v: k for k, v in GROUP_LABELS.items()}
NAV_PAGES = ["Overview", "Trends", "Free Delivery Test", "Forecast & Insights", "Ask Data"]

# Hide Plotly floating toolbar (camera, zoom, pan, lasso, box-select) everywhere
PLOTLY_CONFIG = {
    "displayModeBar": False,
    "responsive": True,
    "scrollZoom": False,
}


def reset_all_filters() -> None:
    st.session_state["f_period"] = "All 16 Weeks"
    st.session_state["f_weeks"] = (1, 16)
    st.session_state["f_cities"] = []
    st.session_state["f_bands"] = []
    st.session_state["f_groups"] = []
    st.session_state["f_fixed"] = True

# ---------------------------------------------------------------------------
# Lucide SVG Icon Library (consistent stroke=2, crisp vector scaling)
# ---------------------------------------------------------------------------
LUCIDE_PATHS: dict[str, str] = {
    "layout-dashboard": (
        '<rect width="7" height="9" x="3" y="3" rx="1"/>'
        '<rect width="7" height="5" x="14" y="3" rx="1"/>'
        '<rect width="7" height="9" x="14" y="12" rx="1"/>'
        '<rect width="7" height="5" x="3" y="16" rx="1"/>'
    ),
    "chart-no-axes-combined": (
        '<path d="M12 16v5"/><path d="M16 14v7"/><path d="M20 10v11"/>'
        '<path d="m22 3-8.646 8.646a.5.5 0 0 1-.708 0L9.354 8.354a.5.5 0 0 0-.707 0L2 15"/>'
        '<path d="M4 18v3"/><path d="M8 14v7"/>'
    ),
    "truck": (
        '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/>'
        '<path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/>'
        '<circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>'
    ),
    "chart-line": (
        '<path d="M3 3v16a2 2 0 0 0 2 2h16"/>'
        '<path d="m19 9-5 5-4-4-3 3"/>'
    ),
    "message-square-text": (
        '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'
        '<path d="M13 8H7"/><path d="M17 12H7"/>'
    ),
    "shopping-bag": (
        '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/>'
        '<path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>'
    ),
    "indian-rupee": (
        '<path d="M6 3h12"/><path d="M6 8h12"/><path d="m6 13 8.5 8"/>'
        '<path d="M6 13h3"/><path d="M9 13c6.667 0 6.667-10 0-10"/>'
    ),
    "receipt": (
        '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/>'
        '<path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/>'
        '<path d="M12 17.5v-11"/>'
    ),
    "trending-up": (
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/>'
        '<polyline points="16 7 22 7 22 13"/>'
    ),
    "users": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "clock": (
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>'
    ),
    "lightbulb": (
        '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/>'
        '<path d="M9 18h6"/><path d="M10 22h4"/>'
    ),
    "moon": (
        '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>'
    ),
    "award": (
        '<circle cx="12" cy="8" r="6"/>'
        '<path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/>'
    ),
    "store": (
        '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/>'
        '<path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/>'
        '<path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/>'
        '<path d="M2 7h20"/>'
    ),
    "building-2": (
        '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/>'
        '<path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/>'
        '<path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/>'
        '<path d="M10 6h4"/><path d="M10 10h4"/><path d="M10 14h4"/><path d="M10 18h4"/>'
    ),
    "bar-chart-3": (
        '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>'
    ),
    "grid-3x3": (
        '<rect width="18" height="18" x="3" y="3" rx="2"/>'
        '<path d="M3 9h18"/><path d="M3 15h18"/><path d="M9 3v18"/><path d="M15 3v18"/>'
    ),
    "send": (
        '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>'
    ),
    "sparkles": (
        '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>'
    ),
    "trash-2": (
        '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>'
        '<path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>'
    ),
    "shield-check": (
        '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "shopping-cart": (
        '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/>'
        '<path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>'
    ),
    "user": (
        '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>'
    ),
}


def lucide_svg(name: str, color: str = "#e11d48", size: int = 18, stroke: float = 2.0) -> str:
    body = LUCIDE_PATHS.get(name, LUCIDE_PATHS["sparkles"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round" style="display:block;flex-shrink:0;">{body}</svg>'
    )


def lucide_data_uri(name: str, color: str = "#334155") -> str:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{LUCIDE_PATHS[name]}</svg>'
    )
    return f"url('data:image/svg+xml,{urllib.parse.quote(svg)}')"


def spark_svg(color: str, seed: int = 0) -> str:
    waves = [
        "M0,26 C18,16 32,32 52,20 C72,8 86,26 110,12 L110,40 L0,40 Z",
        "M0,22 C20,30 38,10 58,20 C78,30 92,14 110,18 L110,40 L0,40 Z",
        "M0,28 C16,24 34,12 56,22 C76,30 92,12 110,10 L110,40 L0,40 Z",
        "M0,20 C22,28 40,8 62,24 C82,34 94,16 110,14 L110,40 L0,40 Z",
    ]
    d = waves[seed % len(waves)]
    return (
        f'<svg viewBox="0 0 110 40" preserveAspectRatio="none" class="kpi-wave">'
        f'<path d="{d}" fill="{color}" fill-opacity="0.14"/></svg>'
    )


def inject_theme_css(active_page: str) -> None:
    nav_icon_map = [
        ("Overview", "layout-dashboard"),
        ("Trends", "chart-no-axes-combined"),
        ("Free Delivery Test", "truck"),
        ("Forecast & Insights", "chart-line"),
        ("Ask Data", "message-square-text"),
    ]
    nav_css_rules = []
    for idx, (label, icon_name) in enumerate(nav_icon_map, start=1):
        is_active = label == active_page
        icon_col = "#ffffff" if is_active else "#334155"
        bg_uri = lucide_data_uri(icon_name, icon_col)
        if is_active:
            btn_bg = "linear-gradient(135deg, #f43f5e 0%, #e11d48 55%, #be123c 100%)"
            btn_fg = "#ffffff"
            btn_border = "1px solid transparent"
            btn_shadow = "0 6px 18px rgba(225, 29, 72, 0.28)"
        else:
            btn_bg = "rgba(255, 255, 255, 0.88)"
            btn_fg = "#1e293b"
            btn_border = "1px solid rgba(226, 232, 240, 0.95)"
            btn_shadow = "0 2px 8px rgba(15, 23, 42, 0.04)"

        nav_css_rules.append(
            f"""
            div[data-testid="stHorizontalBlock"]:has(.zn-nav-anchor) > div:nth-child({idx}) button {{
                background: {btn_bg} !important;
                color: {btn_fg} !important;
                border: {btn_border} !important;
                box-shadow: {btn_shadow} !important;
                border-radius: 999px !important;
                padding: 0.56rem 0.95rem 0.56rem 2.25rem !important;
                font-weight: 600 !important;
                font-size: 0.84rem !important;
                min-height: 2.55rem !important;
                position: relative !important;
                transition: all 0.16s ease !important;
                white-space: nowrap !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.zn-nav-anchor) > div:nth-child({idx}) button p {{
                color: {btn_fg} !important;
                font-weight: 600 !important;
                font-size: 0.84rem !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.zn-nav-anchor) > div:nth-child({idx}) button::before {{
                content: "";
                position: absolute;
                left: 0.88rem;
                top: 50%;
                transform: translateY(-50%);
                width: 15px;
                height: 15px;
                background-image: {bg_uri};
                background-repeat: no-repeat;
                background-size: contain;
                background-position: center;
            }}
            div[data-testid="stHorizontalBlock"]:has(.zn-nav-anchor) > div:nth-child({idx}) button:hover {{
                transform: translateY(-1px);
                border-color: {'transparent' if is_active else 'rgba(225, 29, 72, 0.35)'} !important;
                box-shadow: {'0 8px 22px rgba(225, 29, 72, 0.34)' if is_active else '0 5px 14px rgba(15, 23, 42, 0.08)'} !important;
            }}
            """
        )

    send_uri = lucide_data_uri("send", "#ffffff")
    css = f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

      html, body, [class*="css"] {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
      }}

      /* Soft off-white canvas with very subtle lavender & blush ambient gradients */
      .stApp {{
        background:
          radial-gradient(900px circle at 12% 4%, rgba(233, 213, 255, 0.34), transparent 55%),
          radial-gradient(850px circle at 88% 8%, rgba(254, 205, 211, 0.30), transparent 55%),
          radial-gradient(750px circle at 70% 85%, rgba(224, 231, 255, 0.25), transparent 55%),
          #f7f8fc !important;
        color: #0f172a !important;
      }}

      /* Soft blush-white sidebar */
      section[data-testid="stSidebar"] {{
        background:
          linear-gradient(180deg, #fff5f7 0%, #fdf2f4 55%, #fce7ec 100%) !important;
        border-right: 1px solid rgba(225, 29, 72, 0.10) !important;
      }}
      section[data-testid="stSidebar"] * {{
        color: #1e293b;
      }}
      section[data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] {{
        background-color: #e11d48 !important;
        color: #ffffff !important;
        border-radius: 6px !important;
        font-size: 0.74rem !important;
        font-weight: 600 !important;
      }}
      section[data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] span {{
        color: #ffffff !important;
      }}
      section[data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] svg {{
        fill: #ffffff !important;
        color: #ffffff !important;
      }}

      .block-container {{
        padding-top: 1.05rem !important;
        padding-bottom: 2.2rem !important;
        max-width: 1440px !important;
      }}

      /* Hide Streamlit deploy chrome clutter softly */
      header[data-testid="stHeader"] {{
        background: transparent !important;
      }}

      /* Sidebar Brand Header */
      .sb-brand {{
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 2px;
      }}
      .sb-brand-icon {{
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: linear-gradient(135deg, #f43f5e, #be123c);
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 12px rgba(225, 29, 72, 0.28);
      }}
      .sb-brand-name {{
        font-size: 1.06rem;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.15;
      }}
      .sb-brand-sub {{
        font-size: 0.74rem;
        color: #64748b;
      }}
      .sb-divider {{
        height: 1px;
        background: rgba(225, 29, 72, 0.12);
        margin: 12px 0;
      }}
      .sb-watermark {{
        margin-top: 18px;
        padding: 14px 10px;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.52);
        border: 1px solid rgba(225, 29, 72, 0.08);
        display: flex;
        align-items: center;
        gap: 10px;
      }}

      /* Top Executive Header */
      .hero-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin: 0.1rem 0 0.85rem 0;
        flex-wrap: wrap;
      }}
      .hero-left {{
        border-left: 3.5px solid #e11d48;
        padding-left: 14px;
      }}
      .hero-title {{
        font-size: 1.72rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        color: #0f172a;
        line-height: 1.18;
        margin: 0;
      }}
      .hero-sub {{
        font-size: 0.84rem;
        color: #64748b;
        margin-top: 3px;
      }}
      .hero-badge {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(255, 255, 255, 0.90);
        border: 1px solid rgba(226, 232, 240, 0.95);
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05);
        border-radius: 999px;
        padding: 7px 14px;
        font-size: 0.8rem;
        font-weight: 600;
        color: #1e293b;
      }}
      .hero-badge-icon {{
        width: 22px;
        height: 22px;
        border-radius: 999px;
        background: #fef3c7;
        display: inline-flex;
        align-items: center;
        justify-content: center;
      }}

      /* 5-menu pill nav overrides */
      div[data-testid="stHorizontalBlock"]:has(.zn-nav-anchor) {{
        gap: 0.55rem !important;
        margin-bottom: 0.45rem !important;
      }}
      {"".join(nav_css_rules)}

      /* White glassmorphism KPI cards */
      .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 0.65rem;
        margin: 0.65rem 0 0.75rem 0;
      }}
      @media (max-width: 1220px) {{
        .kpi-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
      }}
      @media (max-width: 680px) {{
        .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      }}
      .kpi-card {{
        position: relative;
        overflow: hidden;
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(226, 232, 240, 0.92);
        border-radius: 15px;
        padding: 12px 13px 11px 13px;
        box-shadow: 0 4px 18px rgba(15, 23, 42, 0.045);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 5px;
        min-height: 102px;
        min-width: 0;
        transition: transform 0.16s ease, box-shadow 0.16s ease;
      }}
      .kpi-card:hover {{
        transform: translateY(-1px);
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.075);
      }}
      .kpi-top {{
        display: flex;
        align-items: center;
        gap: 7px;
        position: relative;
        z-index: 2;
        min-width: 0;
      }}
      .kpi-icon-box {{
        width: 26px;
        height: 26px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .kpi-body {{
        position: relative;
        z-index: 2;
        min-width: 0;
      }}
      .kpi-label {{
        font-size: 0.64rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        text-transform: uppercase;
        color: #64748b;
        line-height: 1.18;
        white-space: normal;
        word-break: keep-all;
      }}
      .kpi-value {{
        font-size: clamp(1.12rem, 1.38vw, 1.42rem);
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #0f172a;
        line-height: 1.2;
        margin: 1px 0 2px 0;
        white-space: nowrap;
      }}
      .kpi-value.pos {{ color: #059669; }}
      .kpi-value.neg {{ color: #e11d48; }}
      .kpi-sub {{
        font-size: 0.70rem;
        color: #64748b;
        font-weight: 500;
        line-height: 1.2;
        white-space: normal;
      }}
      .kpi-wave {{
        position: absolute;
        right: 0;
        bottom: 0;
        width: 68%;
        height: 30px;
        pointer-events: none;
        z-index: 1;
      }}

      /* Quick Takeaway Banner */
      .takeaway-banner {{
        display: flex;
        align-items: center;
        gap: 11px;
        background: linear-gradient(90deg, rgba(255, 255, 255, 0.94) 0%, rgba(255, 241, 242, 0.80) 100%);
        border: 1px solid rgba(254, 205, 211, 0.75);
        border-left: 4px solid #059669;
        border-radius: 13px;
        padding: 11px 16px;
        margin: 0.15rem 0 0.95rem 0;
        box-shadow: 0 3px 14px rgba(15, 23, 42, 0.04);
        font-size: 0.88rem;
        color: #1e293b;
      }}
      .takeaway-banner.warn {{
        border-left-color: #e11d48;
      }}
      .takeaway-icon {{
        width: 28px;
        height: 28px;
        border-radius: 8px;
        background: #ecfdf5;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .takeaway-banner.warn .takeaway-icon {{
        background: #ffe4e6;
      }}

      /* Glass card containers for Streamlit native blocks */
      div[data-testid="stVerticalBlockBorderWrapper"] {{
        background: rgba(255, 255, 255, 0.88) !important;
        backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(226, 232, 240, 0.92) !important;
        border-radius: 16px !important;
        box-shadow: 0 4px 20px rgba(15, 23, 42, 0.045) !important;
        padding: 1rem 1.15rem 0.85rem 1.15rem !important;
      }}

      /* Card header with Lucide icon */
      .card-hdr {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 0.5rem;
        flex-wrap: wrap;
      }}
      .card-hdr-left {{
        display: flex;
        align-items: center;
        gap: 10px;
      }}
      .card-hdr-icon {{
        width: 32px;
        height: 32px;
        border-radius: 9px;
        background: #fff1f2;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }}
      .card-hdr-title {{
        font-size: 1.0rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.2;
      }}
      .card-hdr-sub {{
        font-size: 0.76rem;
        color: #64748b;
        margin-top: 1px;
      }}
      .top-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #ecfdf5;
        color: #065f46;
        border: 1px solid #a7f3d0;
        border-radius: 999px;
        padding: 5px 12px;
        font-size: 0.74rem;
        font-weight: 600;
      }}
      .legend-pills {{
        display: inline-flex;
        align-items: center;
        gap: 12px;
        font-size: 0.74rem;
        color: #475569;
        font-weight: 500;
      }}
      .dot {{
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 999px;
        margin-right: 4px;
      }}

      /* Premium styled HTML analytics tables (sticky headers, hover rows) */
      .zn-table-wrap {{
        width: 100%;
        overflow-x: auto;
        max-height: 410px;
        overflow-y: auto;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        background: #ffffff;
      }}
      table.zn-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 0.83rem;
        min-width: 680px;
      }}
      table.zn-table thead th {{
        position: sticky;
        top: 0;
        z-index: 3;
        background: #f8fafc;
        color: #334155;
        font-weight: 700;
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        padding: 11px 13px;
        border-bottom: 1.5px solid #e2e8f0;
        text-align: left;
        white-space: nowrap;
      }}
      table.zn-table thead th.num,
      table.zn-table tbody td.num {{
        text-align: right;
      }}
      table.zn-table thead th.ctr,
      table.zn-table tbody td.ctr {{
        text-align: center;
      }}
      table.zn-table tbody td {{
        padding: 10px 13px;
        border-bottom: 1px solid #f1f5f9;
        color: #1e293b;
        white-space: nowrap;
      }}
      table.zn-table tbody tr:last-child td {{
        border-bottom: none;
      }}
      table.zn-table tbody tr:hover {{
        background: #fff5f7;
      }}
      .pill-pos {{
        display: inline-block;
        background: #ecfdf5;
        color: #047857;
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.77rem;
      }}
      .pill-neg {{
        display: inline-block;
        background: #fff1f2;
        color: #be123c;
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.77rem;
      }}
      .pill-neutral {{
        display: inline-block;
        background: #f1f5f9;
        color: #475569;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.74rem;
      }}
      .pill-yes {{
        display: inline-block;
        background: #eff6ff;
        color: #1d4ed8;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.74rem;
      }}

      /* Ask Data Premium Conversational UI */
      .ask-hero {{
        background: linear-gradient(120deg, rgba(255,255,255,0.95) 0%, rgba(255,241,242,0.85) 55%, rgba(238,242,255,0.85) 100%);
        border: 1px solid rgba(226, 232, 240, 0.95);
        border-radius: 18px;
        padding: 18px 22px;
        margin-bottom: 0.85rem;
        box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
      }}
      .ask-hero-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        flex-wrap: wrap;
      }}
      .ask-hero-title {{
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 1.38rem;
        font-weight: 800;
        color: #0f172a;
        letter-spacing: -0.02em;
      }}
      .ask-hero-sub {{
        font-size: 0.86rem;
        color: #475569;
        margin-top: 4px;
      }}
      .engine-badge {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 999px;
        padding: 5px 12px;
        font-size: 0.74rem;
        font-weight: 600;
        color: #0f172a;
      }}
      .msg-user-wrap {{
        display: flex;
        justify-content: flex-end;
        margin: 0.5rem 0;
      }}
      .msg-user-bubble {{
        background: linear-gradient(135deg, #f43f5e, #e11d48);
        color: #ffffff;
        padding: 11px 16px;
        border-radius: 16px 16px 4px 16px;
        max-width: 78%;
        font-size: 0.89rem;
        font-weight: 500;
        line-height: 1.45;
        box-shadow: 0 4px 14px rgba(225, 29, 72, 0.22);
      }}
      .msg-ai-hdr {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 6px;
      }}
      .msg-ai-role {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        font-size: 0.78rem;
        font-weight: 700;
        color: #0f172a;
      }}
      .msg-scope {{
        font-size: 0.71rem;
        color: #64748b;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 999px;
        padding: 2px 9px;
      }}

      /* Send button with Lucide send icon */
      div[data-testid="stForm"]:has(.zn-send-anchor) button[kind="primaryFormSubmit"],
      div[data-testid="stForm"]:has(.zn-send-anchor) button {{
        background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        min-height: 2.75rem !important;
        font-weight: 600 !important;
        padding-left: 2.1rem !important;
        position: relative !important;
        box-shadow: 0 4px 14px rgba(225, 29, 72, 0.26) !important;
      }}
      div[data-testid="stForm"]:has(.zn-send-anchor) button::before {{
        content: "";
        position: absolute;
        left: 0.85rem;
        top: 50%;
        transform: translateY(-50%);
        width: 15px;
        height: 15px;
        background-image: {send_uri};
        background-repeat: no-repeat;
        background-size: contain;
      }}
      div[data-testid="stForm"]:has(.zn-send-anchor) input {{
        border-radius: 12px !important;
        min-height: 2.75rem !important;
        background: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        font-size: 0.92rem !important;
      }}

      /* Starter prompt chip buttons */
      div[data-testid="stHorizontalBlock"]:has(.zn-chip-anchor) button {{
        background: rgba(255, 255, 255, 0.92) !important;
        color: #334155 !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 999px !important;
        font-size: 0.78rem !important;
        font-weight: 500 !important;
        padding: 0.4rem 0.8rem !important;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04) !important;
      }}
      div[data-testid="stHorizontalBlock"]:has(.zn-chip-anchor) button:hover {{
        border-color: #fda4af !important;
        background: #fff1f2 !important;
        color: #be123c !important;
      }}

      /* Download button polish */
      div[data-testid="stDownloadButton"] button {{
        background: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 10px !important;
        font-size: 0.8rem !important;
        font-weight: 600 !important;
      }}
      div[data-testid="stDownloadButton"] button:hover {{
        border-color: #e11d48 !important;
        color: #e11d48 !important;
      }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data Loading & Calculations (100% preserved)
# ---------------------------------------------------------------------------
def map_hour_band(h: int) -> str:
    if h in (0, 1):
        return "12–2 AM"
    if h in (2, 3):
        return "2–4 AM"
    if 6 <= h <= 11:
        return "6–11 AM"
    if 12 <= h <= 16:
        return "12–4 PM"
    if 17 <= h <= 21:
        return "5–9 PM"
    return "10–11 PM"


@st.cache_data(show_spinner="Loading cleaned Zippto dataset...")
def load_data():
    df = pd.read_csv(DATA_DIR / "delivered_orders.csv.gz")
    df["hour_band"] = df["hour_ist"].map(map_hour_band)
    df["group_label"] = df["experiment_group"].map(GROUP_LABELS)
    df["window"] = np.where(df["is_night"], "Night", "Day")
    df["var_cm"] = (
        GROSS_MARGIN_RATE * (df["gmv"] - df["discount"])
        + df["delivery_fee"]
        - df["rider_cost_per_order"]
        - PACKAGING_COST
    )

    stores = pd.read_csv(DATA_DIR / "stores.csv")
    tables = {}
    for fn in [
        "m1_data_quality_audit.csv",
        "m3_12_questions.csv",
        "m4_balance_checks.csv",
        "m4_weekly_novelty.csv",
        "m4_experiment_metrics.csv",
        "m4_city_heterogeneity.csv",
        "bonus_4wk_daily_forecast.csv",
        "bonus_4wk_weekly_forecast.csv",
        "bonus_day_halo_stratified.csv",
    ]:
        p = DATA_DIR / fn
        if p.exists():
            tables[fn.replace(".csv", "")] = pd.read_csv(p)
    return df, stores, tables


def compute_night_store_cost(
    sel_cities: list[str],
    sel_weeks: tuple[int, int],
    sel_bands: list[str],
    stores: pd.DataFrame,
    night_order_share: float = 1.0,
) -> float:
    w_lo = max(LAUNCH_WEEK, sel_weeks[0])
    w_hi = sel_weeks[1]
    if w_lo > w_hi:
        return 0.0
    n_nights = (w_hi - w_lo + 1) * 7
    night_bands_selected = sum(1 for b in NIGHT_BANDS if b in sel_bands)
    if night_bands_selected == 0:
        return 0.0
    n_stores = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(sel_cities))].shape[0])
    return n_stores * n_nights * NIGHT_STORE_COST * (night_bands_selected / 2.0) * night_order_share


def style_plotly_light(fig: go.Figure, height: int = 330) -> go.Figure:
    fig.update_layout(
        height=height,
        dragmode=False,
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        margin=dict(l=8, r=14, t=18, b=14),
        font=dict(family="Inter, sans-serif", color="#1e293b", size=12),
    )
    fig.update_xaxes(showgrid=False, linecolor="#e2e8f0", tickfont=dict(color="#334155"), fixedrange=True)
    fig.update_yaxes(gridcolor="#f1f5f9", zerolinecolor="#cbd5e1", tickfont=dict(color="#334155"), fixedrange=True)
    return fig


def card_header(icon_name: str, title: str, subtitle: str = "", right_html: str = "", icon_bg: str = "#fff1f2", icon_color: str = "#e11d48") -> None:
    svg = lucide_svg(icon_name, color=icon_color, size=17)
    sub_html = f'<div class="card-hdr-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="card-hdr">'
        f'<div class="card-hdr-left">'
        f'<div class="card-hdr-icon" style="background:{icon_bg};">{svg}</div>'
        f'<div><div class="card-hdr-title">{html.escape(title)}</div>{sub_html}</div>'
        f'</div>'
        f'<div>{right_html}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_kpi_cards(items: list[tuple]) -> None:
    """Each item: (label, value, sub, tone, icon_name, icon_bg, icon_color[, tooltip])."""
    parts = []
    for idx, item in enumerate(items):
        label, value, sub, tone, icon_name, icon_bg, icon_color = item[:7]
        tip = item[7] if len(item) > 7 else ""
        title_attr = f' title="{html.escape(tip)}"' if tip else ""
        val_cls = f"kpi-value {tone}" if tone else "kpi-value"
        wave_col = "#059669" if tone == "pos" else ("#e11d48" if tone == "neg" else icon_color)
        parts.append(
            f'<div class="kpi-card"{title_attr}>'
            f'<div class="kpi-top">'
            f'<div class="kpi-icon-box" style="background:{icon_bg};">{lucide_svg(icon_name, icon_color, 14)}</div>'
            f'<div class="kpi-label">{html.escape(label)}</div>'
            f'</div>'
            f'<div class="kpi-body">'
            f'<div class="{val_cls}">{html.escape(value)}</div>'
            f'<div class="kpi-sub">{html.escape(sub)}</div>'
            f'</div>'
            f'{spark_svg(wave_col, idx)}'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-grid">{"".join(parts)}</div>', unsafe_allow_html=True)


def render_city_comparison_table(city_tbl: pd.DataFrame) -> None:
    rows_html = []
    for _, r in city_tbl.iterrows():
        prof = float(r["Profit/Order ₹"])
        pill_cls = "pill-pos" if prof >= 0 else "pill-neg"
        ot = float(r["On-Time %"])
        ot_style = "color:#047857;font-weight:700;" if ot >= 70 else "color:#334155;font-weight:600;"
        rows_html.append(
            f"<tr>"
            f"<td><b>{html.escape(str(r['City']))}</b></td>"
            f'<td class="num">{int(r["Orders"]):,}</td>'
            f'<td class="num">₹{float(r["Net Sales ₹"]):,.0f}</td>'
            f'<td class="num">₹{float(r["Avg Order ₹"]):,.0f}</td>'
            f'<td class="num">₹{float(r["Pre-Rent ₹"]):+,.2f}</td>'
            f'<td class="num">₹{float(r["Store Cost ₹"]):,.0f}</td>'
            f'<td class="num"><span class="{pill_cls}">₹{prof:+,.2f}</span></td>'
            f'<td class="num" style="{ot_style}">{ot:.1f}%</td>'
            f"</tr>"
        )
    table_html = (
        '<div class="zn-table-wrap"><table class="zn-table">'
        '<thead><tr>'
        '<th>City</th>'
        '<th class="num">Orders</th>'
        '<th class="num">Net Sales (₹)</th>'
        '<th class="num">Avg Order (₹)</th>'
        '<th class="num">Pre-Rent (₹)</th>'
        '<th class="num">Store Cost (₹)</th>'
        '<th class="num">Profit / Order (₹)</th>'
        '<th class="num">On-Time %</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        '</table></div>'
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_store_table(store_tbl: pd.DataFrame) -> None:
    if len(store_tbl) == 0:
        st.info("No stores match your search.")
        return
    rows_html = []
    for _, r in store_tbl.iterrows():
        prof = float(r["Profit/Order ₹"])
        pill_cls = "pill-pos" if prof >= 0 else "pill-neg"
        late_cls = "pill-yes" if r["Open Late"] == "Yes" else "pill-neutral"
        rows_html.append(
            f"<tr>"
            f"<td><b>{html.escape(str(r['Store']))}</b></td>"
            f"<td>{html.escape(str(r['City']))}</td>"
            f'<td class="ctr"><span class="{late_cls}">{html.escape(str(r["Open Late"]))}</span></td>'
            f'<td class="num">{int(r["Orders"]):,}</td>'
            f'<td class="num">{float(r["Night / Day"]):.1f}</td>'
            f'<td class="num">₹{float(r["Net Sales ₹"]):,.0f}</td>'
            f'<td class="num">₹{float(r["Avg Order ₹"]):,.0f}</td>'
            f'<td class="num"><span class="{pill_cls}">₹{prof:+,.2f}</span></td>'
            f'<td class="num">₹{float(r["Total Profit ₹"]):+,.0f}</td>'
            f'<td class="num">{float(r["On-Time %"]):.1f}%</td>'
            f"</tr>"
        )
    table_html = (
        '<div class="zn-table-wrap"><table class="zn-table">'
        '<thead><tr>'
        '<th>Store</th>'
        '<th>City</th>'
        '<th class="ctr">Open Late</th>'
        '<th class="num">Orders</th>'
        '<th class="num">Night / Day</th>'
        '<th class="num">Net Sales (₹)</th>'
        '<th class="num">Avg Order (₹)</th>'
        '<th class="num">Profit / Order (₹)</th>'
        '<th class="num">Total Profit (₹)</th>'
        '<th class="num">On-Time %</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        '</table></div>'
    )
    st.markdown(table_html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Initialize Session State & Load Data
# ---------------------------------------------------------------------------
if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Overview"
if "chat_messages" not in st.session_state:
    st.session_state["chat_messages"] = []
if "ask_ctx" not in st.session_state:
    st.session_state["ask_ctx"] = init_context()
# Default = NO filters applied (shows complete 16-week dataset!)
if "f_period" not in st.session_state:
    st.session_state["f_period"] = "All 16 Weeks"
if "f_cities" not in st.session_state:
    st.session_state["f_cities"] = []
if "f_bands" not in st.session_state:
    st.session_state["f_bands"] = []
if "f_groups" not in st.session_state:
    st.session_state["f_groups"] = []
if "f_fixed" not in st.session_state:
    st.session_state["f_fixed"] = True

inject_theme_css(st.session_state["active_page"])
df, stores, tables = load_data()

# ---------------------------------------------------------------------------
# Sidebar Filters (Empty = ALL data, zero forced selections!)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f'<div class="sb-brand">'
        f'<div class="sb-brand-icon">{lucide_svg("moon", "#ffffff", 19)}</div>'
        f'<div><div class="sb-brand-name">Zippto Night Owl</div>'
        f'<div class="sb-brand-sub">Optional filters (empty = all data)</div></div>'
        f'</div>'
        f'<div class="sb-divider"></div>',
        unsafe_allow_html=True,
    )

    period = st.radio(
        "Period",
        ["All 16 Weeks", "After Launch", "Before Launch"],
        key="f_period",
        help="Night delivery (12–4 AM) launched in Week 9 (28 Sep 2026).",
    )
    w_min, w_max = (9, 16) if period == "After Launch" else (1, 8) if period == "Before Launch" else (1, 16)
    # Clamp stored week slider safely whenever Period changes
    if "f_weeks" not in st.session_state or st.session_state["f_weeks"][0] < w_min or st.session_state["f_weeks"][1] > w_max:
        st.session_state["f_weeks"] = (w_min, w_max)
    sel_weeks = st.slider("Weeks", min_value=w_min, max_value=w_max, key="f_weeks")

    raw_cities = st.multiselect(
        "City",
        CITIES,
        key="f_cities",
        placeholder="All cities (no filter)",
        help="Leave empty to include all 4 cities.",
    )
    raw_bands = st.multiselect(
        "Time of Day",
        BAND_ORDER,
        key="f_bands",
        placeholder="All time slots (no filter)",
        help="Leave empty to include all hours.",
    )
    raw_group_labels = st.multiselect(
        "Customer Group",
        ["Free Delivery", "Paid Fee"],
        key="f_groups",
        placeholder="All customer groups",
        help="Free Delivery = ₹0 night fee test group. Paid Fee = ₹25 normal fee group.",
    )

    include_fixed = st.checkbox(
        "Include ₹2,300 night store cost",
        key="f_fixed",
        help="Adds the fixed cost to keep each night-enabled store open from 12–4 AM (Weeks 9–16 only).",
    )

    st.button("Clear all filters", on_click=reset_all_filters, use_container_width=True)

    st.markdown(
        f'<div class="sb-watermark">'
        f'{lucide_svg("shopping-cart", "#e11d48", 22, 1.75)}'
        f'<div><div style="font-size:0.76rem;font-weight:700;color:#0f172a;">316,981 Clean Orders</div>'
        f'<div style="font-size:0.69rem;color:#64748b;">Complete dataset · IST · Verified</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

# Resolve empty selections -> COMPLETE dataset (no forced filters!)
sel_cities = raw_cities if raw_cities else list(CITIES)
sel_bands = raw_bands if raw_bands else list(BAND_ORDER)
sel_group_labels = raw_group_labels if raw_group_labels else ["Free Delivery", "Paid Fee"]
sel_groups = [LABEL_TO_GROUP[g] for g in sel_group_labels]

active_tags = []
if period != "All 16 Weeks":
    active_tags.append(period)
elif sel_weeks != (1, 16):
    active_tags.append(f"Weeks {sel_weeks[0]}–{sel_weeks[1]}")
if raw_cities:
    active_tags.append(", ".join(raw_cities))
if raw_bands:
    active_tags.append(", ".join(raw_bands))
if raw_group_labels:
    active_tags.append(", ".join(raw_group_labels))
filter_status_text = (
    f"Active filters: {' · '.join(active_tags)}"
    if active_tags
    else "Showing complete dataset (no filters applied)"
)

# Apply filters
mask = (
    df["week_num"].between(sel_weeks[0], sel_weeks[1])
    & df["city"].isin(sel_cities)
    & df["hour_band"].isin(sel_bands)
    & df["experiment_group"].isin(sel_groups)
)
fdf = df.loc[mask].copy()

active_filters = {
    "period": period,
    "weeks": sel_weeks,
    "cities": sel_cities,
    "bands": sel_bands,
    "groups": sel_groups,
    "include_fixed": include_fixed,
}

# ---------------------------------------------------------------------------
# Top Brand Header + 5-Menu Pill Navigation
# ---------------------------------------------------------------------------
st.markdown(
    f'<div class="hero-row">'
    f'<div class="hero-left">'
    f'<div class="hero-title">Zippto Night Owl</div>'
    f'<div class="hero-sub">Do late-night (12–4 AM) grocery orders make or lose money? &nbsp;·&nbsp; '
    f'<b>{len(fdf):,}</b> orders &nbsp;·&nbsp; {html.escape(filter_status_text)}</div>'
    f'</div>'
    f'<div class="hero-badge">'
    f'<span class="hero-badge-icon">{lucide_svg("moon", "#d97706", 13)}</span>'
    f'Night Shift Analytics'
    f'{lucide_svg("bar-chart-3", "#e11d48", 14)}'
    f'</div>'
    f'</div>',
    unsafe_allow_html=True,
)

# Modern pill-style navigation bar (5 menus with Lucide SVG icons)
nav_cols = st.columns([1.05, 0.92, 1.38, 1.42, 0.98])
for i, (col, page_name) in enumerate(zip(nav_cols, NAV_PAGES)):
    with col:
        if i == 0:
            st.markdown('<span class="zn-nav-anchor" style="display:none;"></span>', unsafe_allow_html=True)
        if st.button(page_name, key=f"nav_{page_name}", use_container_width=True):
            st.session_state["active_page"] = page_name
            st.rerun()

active_page = st.session_state["active_page"]

if len(fdf) == 0 and active_page != "Ask Data":
    if period == "Before Launch" and any(b in NIGHT_BANDS for b in raw_bands):
        st.info(
            "Night delivery (12–4 AM) did not exist before Week 9 (28 Sep 2026). "
            "Switch **Period** to **After Launch** or **All 16 Weeks**, or click **Clear all filters** to view all orders."
        )
    else:
        st.info("No orders match this filter combination. Click **Clear all filters** in the sidebar to view the complete dataset.")
    st.button("Reset to complete dataset", on_click=reset_all_filters, key="empty_reset_btn")
    st.stop()

# Shared KPI computation (preserved identically)
if include_fixed:
    if len(sel_groups) == 1:
        base_night = df[
            df["week_num"].between(sel_weeks[0], sel_weeks[1])
            & df["city"].isin(sel_cities)
            & df["hour_band"].isin(sel_bands)
            & (df["is_night"] == True)
        ]
        share = int(fdf["is_night"].sum()) / len(base_night) if len(base_night) > 0 else 0.0
    else:
        share = 1.0
    fixed_cost_total = compute_night_store_cost(sel_cities, sel_weeks, sel_bands, stores, share)
else:
    fixed_cost_total = 0.0

total_orders = len(fdf)
if total_orders > 0:
    gross_gmv = float(fdf["gmv"].sum())
    total_refunds = float(fdf["refund_amount"].sum())
    net_gmv = gross_gmv - total_refunds
    refund_rate = 100.0 * total_refunds / gross_gmv if gross_gmv > 0 else 0.0
    aov = float(fdf["gmv"].mean())
    var_cm_total = float(fdf["var_cm"].sum())
    cm_total = var_cm_total - fixed_cost_total
    cm_per_order = cm_total / total_orders
    var_cm_per_order = var_cm_total / total_orders
    on_time_pct = 100.0 * float(fdf["is_on_time"].mean())
    cust_counts = fdf.groupby("customer_id").size()
    repeat_rate = 100.0 * float((cust_counts >= 2).mean())
    night_share = 100.0 * float(fdf["is_night"].mean())
else:
    gross_gmv = total_refunds = net_gmv = refund_rate = aov = 0.0
    var_cm_total = cm_total = cm_per_order = var_cm_per_order = 0.0
    on_time_pct = repeat_rate = night_share = 0.0
    cust_counts = pd.Series(dtype=int)

# ===========================================================================
# PAGE 1: OVERVIEW (Default)
# ===========================================================================
if active_page == "Overview":
    render_kpi_cards([
        ("Orders", f"{total_orders:,}", f"{night_share:.1f}% at night", "", "shopping-bag", "#fff1f2", "#e11d48",
         "Total delivered orders after removing duplicates, test orders, refunds, and cancellations."),
        ("Net Sales", fmt_inr(net_gmv), f"{refund_rate:.2f}% refunded", "", "indian-rupee", "#eff6ff", "#2563eb",
         "Total order value minus refunded money."),
        ("Average Order", f"₹{aov:,.0f}", f"₹{fdf['discount'].mean():.0f} avg discount", "", "receipt", "#f5f3ff", "#7c3aed",
         "Average grocery basket value (GMV) per order."),
        (
            "Profit / Order",
            f"₹{cm_per_order:+,.2f}",
            f"{fmt_inr(cm_total)} total",
            "pos" if cm_per_order >= 0 else "neg",
            "trending-up",
            "#ecfdf5" if cm_per_order >= 0 else "#fff1f2",
            "#059669" if cm_per_order >= 0 else "#e11d48",
            "Final profit left per order after paying product cost, rider, packaging, and night store cost.",
        ),
        ("Repeat Buyers", f"{repeat_rate:.1f}%", f"{len(cust_counts):,} customers", "", "users", "#fef2f2", "#e11d48",
         "Percentage of customers who placed 2 or more orders in this view."),
        ("On-Time %", f"{on_time_pct:.1f}%", f"{fdf['delivered_minutes'].mean():.1f} min avg", "", "clock", "#fff7ed", "#ea580c",
         "Percentage of orders delivered within the promised time (10 min day, 15 min night)."),
    ])

    with st.expander("New here? How to read this dashboard (30-second guide)", expanded=False):
        st.markdown(
            "- **No filters needed:** By default, you are viewing the **complete dataset (316,981 delivered orders across all 16 weeks)**.\n"
            "- **Compare night vs day:** Open the left sidebar and pick **Time of Day** → `12–2 AM` / `2–4 AM` (night) or `6–11 AM` / `5–9 PM` (day).\n"
            "- **Hover over any KPI card or chart** to see simple explanations and exact numbers — click **Clear all filters** anytime to reset.\n"
            "- **Have a question?** Open the **Ask Data** tab and ask anything in plain English!"
        )

    # Quick Takeaway Banner
    if cm_per_order < 0:
        st.markdown(
            f'<div class="takeaway-banner warn">'
            f'<div class="takeaway-icon">{lucide_svg("lightbulb", "#e11d48", 16)}</div>'
            f'<div><b>Quick takeaway:</b> This selection earns <b>₹{var_cm_per_order:+.2f}</b> per order before night store cost, '
            f'then drops to <b>₹{cm_per_order:+.2f}</b> per order after fixed store cost ({fmt_inr(fixed_cost_total)}).</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="takeaway-banner">'
            f'<div class="takeaway-icon">{lucide_svg("lightbulb", "#059669", 16)}</div>'
            f'<div><b>Quick takeaway:</b> This selection is profitable at <b>₹{cm_per_order:+.2f}</b> per order '
            f'({fmt_inr(cm_total)} total contribution margin).</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Compute city summary table
    city_rows = []
    for city in sel_cities:
        cf = fdf[fdf["city"] == city]
        if len(cf) == 0:
            continue
        if include_fixed:
            if len(sel_groups) == 1:
                bn = df[
                    df["week_num"].between(sel_weeks[0], sel_weeks[1])
                    & (df["city"] == city)
                    & df["hour_band"].isin(sel_bands)
                    & (df["is_night"] == True)
                ]
                sh = int(cf["is_night"].sum()) / len(bn) if len(bn) > 0 else 0.0
            else:
                sh = 1.0
            c_fix = compute_night_store_cost([city], sel_weeks, sel_bands, stores, sh)
        else:
            c_fix = 0.0
        c_cm = float(cf["var_cm"].sum()) - c_fix
        city_rows.append({
            "City": city,
            "Orders": len(cf),
            "Net Sales ₹": round(float((cf["gmv"] - cf["refund_amount"]).sum()), 0),
            "Avg Order ₹": round(float(cf["gmv"].mean()), 0),
            "Pre-Rent ₹": round(float(cf["var_cm"].mean()), 2),
            "Store Cost ₹": round(c_fix, 0),
            "Profit/Order ₹": round(c_cm / len(cf), 2),
            "On-Time %": round(100 * float(cf["is_on_time"].mean()), 1),
        })
    city_tbl = pd.DataFrame(city_rows).sort_values("Net Sales ₹", ascending=False)
    top_city_row = city_tbl.sort_values("Profit/Order ₹", ascending=False).iloc[0]

    # Row: Heatmap + City Horizontal Bar Chart
    c_left, c_right = st.columns([1.22, 1.0], gap="medium")

    with c_left:
        with st.container(border=True):
            card_header(
                "grid-3x3",
                "Profit per Order by City & Time",
                "Shows profit per order across each city and time slot (Green = profit, Orange/Red = loss).",
                right_html=(
                    '<span class="legend-pills">'
                    '<span><span class="dot" style="background:#fdba74;"></span>Low</span>'
                    '<span><span class="dot" style="background:#047857;"></span>High</span>'
                    '</span>'
                ),
            )
            hb_rows = []
            for city in sel_cities:
                for band in sel_bands:
                    sub = fdf[(fdf["city"] == city) & (fdf["hour_band"] == band)]
                    if len(sub) == 0:
                        continue
                    if include_fixed and band in NIGHT_BANDS:
                        city_all_night = fdf[(fdf["city"] == city) & (fdf["is_night"] == True)]
                        sh_grp = 1.0
                        if len(sel_groups) == 1:
                            bn = df[
                                df["week_num"].between(sel_weeks[0], sel_weeks[1])
                                & (df["city"] == city)
                                & df["hour_band"].isin(sel_bands)
                                & (df["is_night"] == True)
                            ]
                            sh_grp = len(city_all_night) / len(bn) if len(bn) > 0 else 0.0
                        c_fix_n = compute_night_store_cost([city], sel_weeks, sel_bands, stores, sh_grp)
                        alloc = c_fix_n / len(city_all_night) if len(city_all_night) > 0 else 0.0
                    else:
                        alloc = 0.0
                    hb_rows.append({"City": city, "Time": band, "Profit": float(sub["var_cm"].mean()) - alloc})
            if hb_rows:
                piv = pd.DataFrame(hb_rows).pivot(index="City", columns="Time", values="Profit")
                piv = piv.reindex(columns=[b for b in BAND_ORDER if b in piv.columns])
                piv = piv.reindex(index=[c for c in CITIES if c in piv.index])
                fig_hm = px.imshow(
                    piv,
                    text_auto=".0f",
                    color_continuous_scale=["#fb923c", "#fde68a", "#059669", "#047857"],
                    color_continuous_midpoint=0,
                    aspect="auto",
                )
                fig_hm.update_traces(textfont=dict(size=12, family="Inter, sans-serif"))
                fig_hm.update_layout(coloraxis_showscale=False, xaxis_title="", yaxis_title="", xaxis_side="top")
                style_plotly_light(fig_hm, 305)
                fig_hm.update_yaxes(showgrid=False)
                st.plotly_chart(fig_hm, use_container_width=True, config=PLOTLY_CONFIG)

    with c_right:
        with st.container(border=True):
            card_header(
                "bar-chart-3",
                "Profit per Order by City",
                "Compares average profit left on each order in every city — longest green bar performs best.",
                right_html=(
                    f'<span class="top-pill">{lucide_svg("award", "#059669", 13)}'
                    f'{html.escape(str(top_city_row["City"]))} · Top Performer</span>'
                ),
            )
            plot_c = city_tbl.sort_values("Profit/Order ₹", ascending=True)
            fig_city = px.bar(
                plot_c,
                x="Profit/Order ₹",
                y="City",
                orientation="h",
                color="Profit/Order ₹",
                color_continuous_scale=["#e11d48", "#fb923c", "#059669", "#047857"],
                color_continuous_midpoint=0,
                text="Profit/Order ₹",
            )
            fig_city.update_traces(
                texttemplate="₹%{text:+.2f}",
                textposition="outside",
                marker_line_width=0,
                width=0.62,
            )
            style_plotly_light(fig_city, 305)
            x_min = min(0.0, float(plot_c["Profit/Order ₹"].min()) * 1.25)
            x_max = max(0.0, float(plot_c["Profit/Order ₹"].max()) * 1.22)
            fig_city.update_layout(
                coloraxis_showscale=False,
                yaxis_title="",
                xaxis_title="",
                xaxis_range=[x_min, x_max],
            )
            fig_city.update_yaxes(showgrid=False)
            fig_city.update_xaxes(showgrid=True, gridcolor="#f1f5f9")
            st.plotly_chart(fig_city, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)

    # City Comparison Card
    with st.container(border=True):
        card_header(
            "building-2",
            "City Comparison",
            "Compares total orders, sales, basket size, costs, profit per order, and on-time delivery side by side for every city.",
            icon_bg="#eff6ff",
            icon_color="#2563eb",
        )
        render_city_comparison_table(city_tbl)

    st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)

    # Store Drill-Down Card (search + city selector + CSV export + premium table)
    with st.container(border=True):
        hdr_col, search_col, exp_col = st.columns([2.2, 1.35, 0.72])
        with hdr_col:
            card_header(
                "store",
                "Store Drill-Down",
                "See every individual store — search by store ID, filter by city, or export this table as CSV.",
            )

        # Build store table across ALL selected cities so search works effortlessly
        city_choice_opts = ["All Selected Cities"] + sel_cities
        n_nights_sel = max(0, (sel_weeks[1] - max(LAUNCH_WEEK, sel_weeks[0]) + 1) * 7)
        nb_sel = sum(1 for b in NIGHT_BANDS if b in sel_bands)
        store_rows = []
        for sid, g in fdf.groupby("store_id"):
            is_ne = bool(g["night_enabled"].iloc[0])
            scity = str(g["city"].iloc[0])
            if include_fixed and is_ne and n_nights_sel > 0 and nb_sel > 0:
                if len(sel_groups) == 1:
                    bs = df[
                        df["week_num"].between(sel_weeks[0], sel_weeks[1])
                        & (df["store_id"] == sid)
                        & df["hour_band"].isin(sel_bands)
                        & (df["is_night"] == True)
                    ]
                    sh = int(g["is_night"].sum()) / len(bs) if len(bs) > 0 else 0.0
                else:
                    sh = 1.0
                s_fix = n_nights_sel * NIGHT_STORE_COST * (nb_sel / 2.0) * sh
            else:
                s_fix = 0.0
            s_cm = float(g["var_cm"].sum()) - s_fix
            store_rows.append({
                "Store": sid,
                "City": scity,
                "Open Late": "Yes" if is_ne else "No",
                "Orders": len(g),
                "Night / Day": round(int(g["is_night"].sum()) / n_nights_sel, 1) if n_nights_sel > 0 else 0.0,
                "Net Sales ₹": round(float((g["gmv"] - g["refund_amount"]).sum()), 0),
                "Avg Order ₹": round(float(g["gmv"].mean()), 0),
                "Profit/Order ₹": round(s_cm / len(g), 2),
                "Total Profit ₹": round(s_cm, 0),
                "On-Time %": round(100 * float(g["is_on_time"].mean()), 1),
            })
        full_store_tbl = pd.DataFrame(store_rows).sort_values("Profit/Order ₹", ascending=False)

        with search_col:
            store_search = st.text_input(
                "Search store",
                placeholder="Search store ID or city...",
                label_visibility="collapsed",
                key="store_search_input",
            )
        drill_city = st.selectbox("Focus city", city_choice_opts, index=0, key="drill_city_select")

        view_store_tbl = full_store_tbl.copy()
        if drill_city != "All Selected Cities":
            view_store_tbl = view_store_tbl[view_store_tbl["City"] == drill_city]
        if store_search.strip():
            term = store_search.strip().lower()
            view_store_tbl = view_store_tbl[
                view_store_tbl["Store"].str.lower().str.contains(term, na=False)
                | view_store_tbl["City"].str.lower().str.contains(term, na=False)
            ]

        with exp_col:
            st.download_button(
                "Export CSV",
                data=view_store_tbl.to_csv(index=False).encode("utf-8"),
                file_name="zippto_store_drilldown.csv",
                mime="text/csv",
                use_container_width=True,
            )

        render_store_table(view_store_tbl)
        st.caption("Tip: Leave sidebar filters empty anytime to see all stores across the complete dataset.")

# ===========================================================================
# PAGE 2: TRENDS
# ===========================================================================
elif active_page == "Trends":
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        with st.container(border=True):
            card_header("chart-no-axes-combined", "Weekly Orders", "Shows how many orders were placed each week, split into Day (green) and Night (red).")
            wk = fdf.groupby(["week_num", "window"], as_index=False).agg(orders=("order_id", "count"))
            wk["Week"] = "W" + wk["week_num"].astype(str)
            fig_wk = px.bar(
                wk, x="Week", y="orders", color="window", barmode="stack",
                color_discrete_map={"Day": "#059669", "Night": "#e11d48"},
                labels={"orders": "Orders", "window": ""},
            )
            style_plotly_light(fig_wk, 340)
            fig_wk.update_layout(legend=dict(orientation="h", y=1.10))
            st.plotly_chart(fig_wk, use_container_width=True, config=PLOTLY_CONFIG)

    with col2:
        with st.container(border=True):
            card_header("clock", "Orders & Pre-Rent Profit by Hour", "Bars show order volume each hour; the green line shows profit per order before fixed night store cost.", icon_bg="#eff6ff", icon_color="#2563eb")
            hr = fdf.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), profit=("var_cm", "mean"))
            fig_hr = go.Figure()
            fig_hr.add_bar(x=hr["hour_ist"], y=hr["orders"], name="Orders", marker_color="#fda4af", yaxis="y1")
            fig_hr.add_scatter(x=hr["hour_ist"], y=hr["profit"], name="Pre-Rent ₹", mode="lines+markers", line=dict(color="#059669", width=2.5), yaxis="y2")
            style_plotly_light(fig_hr, 340)
            fig_hr.update_layout(
                xaxis=dict(title="Hour of Day (IST)", tickmode="linear", dtick=2),
                yaxis=dict(title="Orders"),
                yaxis2=dict(title="₹ per order", overlaying="y", side="right", showgrid=False),
                legend=dict(orientation="h", y=1.10),
            )
            st.plotly_chart(fig_hr, use_container_width=True, config=PLOTLY_CONFIG)

    fn_only = fdf[(fdf["since_launch"] == True) & (fdf["is_night"] == True)]
    if len(fn_only) > 0:
        st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            card_header(
                "moon",
                "Late-Night Profit Hour by Hour",
                "Fixed store night cost split evenly across 4 open hours at ₹575 per store-hour",
                icon_bg="#fef3c7",
                icon_color="#d97706",
            )
            n_nights_h = max(1, (sel_weeks[1] - max(LAUNCH_WEEK, sel_weeks[0]) + 1) * 7)
            n_st_h = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(sel_cities))].shape[0])
            hr_pool = n_st_h * n_nights_h * (NIGHT_STORE_COST / 4.0)
            nh = fn_only.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"))
            nh["Profit ₹"] = (nh["var_cm"] - hr_pool) / nh["orders"]
            nh["Hour"] = nh["hour_ist"].map({0: "12–1 AM", 1: "1–2 AM", 2: "2–3 AM", 3: "3–4 AM"})
            fig_nh = px.bar(
                nh, x="Hour", y="Profit ₹", color="Profit ₹",
                color_continuous_scale=["#e11d48", "#fb923c", "#059669"],
                color_continuous_midpoint=0,
                text=nh["Profit ₹"].map(lambda v: f"₹{v:+.1f}"),
            )
            fig_nh.update_traces(textposition="outside", width=0.50)
            style_plotly_light(fig_nh, 320)
            fig_nh.update_layout(coloraxis_showscale=False, xaxis_title="", yaxis_title="₹ per order")
            st.plotly_chart(fig_nh, use_container_width=True, config=PLOTLY_CONFIG)

# ===========================================================================
# PAGE 3: FREE DELIVERY TEST
# ===========================================================================
elif active_page == "Free Delivery Test":
    render_kpi_cards([
        ("Split Check", "PASS", "21,098 vs 20,902 users", "pos", "shield-check", "#ecfdf5", "#059669"),
        ("8-Week Lift", "+14.8%", "More orders on average", "", "trending-up", "#eff6ff", "#2563eb"),
        ("Week 16 Lift", "0.0%", "Promo effect faded", "neg", "clock", "#fff1f2", "#e11d48"),
        ("Fee Loss", "−₹2.63 L", "₹12.48 lost per user", "neg", "indian-rupee", "#fff1f2", "#e11d48"),
        ("New Buyers", "No Change", "21.5% vs 21.2%", "", "users", "#f5f3ff", "#7c3aed"),
        ("Day Spillover", "None", "Same daytime orders", "", "truck", "#fff7ed", "#ea580c"),
    ])

    st.markdown(
        f'<div class="takeaway-banner warn">'
        f'<div class="takeaway-icon">{lucide_svg("lightbulb", "#e11d48", 16)}</div>'
        f'<div><b>Bottom line:</b> Free night delivery boosted orders only during launch weeks. '
        f'By Week 16 it added <b>zero extra orders</b> while giving away ₹25 per order.</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if "m4_weekly_novelty" in tables:
        wn = tables["m4_weekly_novelty"].copy()
        wn["Week"] = "W" + wn["week_num"].astype(str)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with st.container(border=True):
                card_header("chart-line", "Orders per User by Week", "Compares average night orders per customer: Free Delivery (red) vs Paid ₹25 Fee (dashed grey).")
                fig_n1 = go.Figure()
                fig_n1.add_scatter(x=wn["Week"], y=wn["free_orders_per_user"], mode="lines+markers", name="Free Delivery", line=dict(color="#e11d48", width=2.6))
                fig_n1.add_scatter(x=wn["Week"], y=wn["ctrl_orders_per_user"], mode="lines+markers", name="Paid Fee ₹25", line=dict(color="#64748b", width=2.2, dash="dash"))
                style_plotly_light(fig_n1, 325)
                fig_n1.update_layout(legend=dict(orientation="h", y=1.10))
                st.plotly_chart(fig_n1, use_container_width=True, config=PLOTLY_CONFIG)

        with c2:
            with st.container(border=True):
                card_header("trending-up", "Weekly Order Lift %", "Shows extra % orders gained from free delivery each week — notice it drops from +37% down to 0% by Week 16.", icon_bg="#eff6ff", icon_color="#2563eb")
                fig_n2 = go.Figure()
                fig_n2.add_scatter(x=wn["Week"], y=wn["rel_ci95_high"], mode="lines", line=dict(width=0), showlegend=False)
                fig_n2.add_scatter(
                    x=wn["Week"], y=wn["rel_ci95_low"], mode="lines", line=dict(width=0),
                    fill="tonexty", fillcolor="rgba(225,29,72,0.12)", name="95% Range",
                )
                fig_n2.add_scatter(
                    x=wn["Week"], y=wn["rel_lift_pct"], mode="lines+markers+text",
                    text=wn["rel_lift_pct"].map(lambda v: f"{v:+.0f}%"), textposition="top center",
                    name="Lift %", line=dict(color="#e11d48", width=2.6),
                )
                fig_n2.add_hline(y=0, line_dash="dash", line_color="#94a3b8")
                style_plotly_light(fig_n2, 325)
                fig_n2.update_layout(legend=dict(orientation="h", y=1.10), yaxis_title="% vs Paid Fee")
                st.plotly_chart(fig_n2, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        card_header("building-2", "Profit Impact by City", "Free delivery loses variable margin in every city", icon_bg="#eff6ff", icon_color="#2563eb")
        if "m4_city_heterogeneity" in tables:
            ch = tables["m4_city_heterogeneity"].rename(columns={
                "city": "City",
                "free_orders_per_user": "Free Ord/User",
                "ctrl_orders_per_user": "Paid Ord/User",
                "rel_lift_pct": "Order Lift %",
                "diff_var_cm_per_user": "Profit Diff ₹/User",
                "p_value_cm": "p-value",
            })
            st.dataframe(
                ch[["City", "Free Ord/User", "Paid Ord/User", "Order Lift %", "Profit Diff ₹/User", "p-value"]].round(3),
                use_container_width=True,
                hide_index=True,
            )

        with st.expander("See all 15 statistical test metrics"):
            if "m4_experiment_metrics" in tables:
                em = tables["m4_experiment_metrics"][["metric", "free_delivery", "control", "rel_lift_pct", "p_value", "sig_5pct"]].copy()
                em.columns = ["Metric", "Free Delivery", "Paid Fee", "Lift %", "p-value", "Significant"]
                st.dataframe(em.round(4), use_container_width=True, hide_index=True)

# ===========================================================================
# PAGE 4: FORECAST & INSIGHTS
# ===========================================================================
elif active_page == "Forecast & Insights":
    with st.container(border=True):
        card_header("chart-line", "Next 4 Weeks Night Demand Forecast", "Green shows past daily night orders; red shows predicted orders for Weeks 17–20 (~3,605/week, 3.7% error).")
        if "bonus_4wk_daily_forecast" in tables:
            fc = tables["bonus_4wk_daily_forecast"].copy()
            fc["date"] = pd.to_datetime(fc["order_date_ist"])
            act = (
                df[(df["since_launch"] == True) & (df["is_night"] == True)]
                .groupby("order_date_ist", as_index=False)["order_id"].count()
                .rename(columns={"order_id": "actual"})
            )
            act["date"] = pd.to_datetime(act["order_date_ist"])

            fig_fc = go.Figure()
            fig_fc.add_scatter(x=act["date"], y=act["actual"], mode="lines+markers", name="Actual", line=dict(color="#059669", width=2), marker=dict(size=4))
            fig_fc.add_scatter(x=fc["date"], y=fc["pi95_high"], mode="lines", line=dict(width=0), showlegend=False)
            fig_fc.add_scatter(x=fc["date"], y=fc["pi95_low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(225,29,72,0.12)", name="95% Range")
            fig_fc.add_scatter(x=fc["date"], y=fc["forecast_orders"], mode="lines+markers", name="Forecast", line=dict(color="#e11d48", width=2.4), marker=dict(size=4))
            style_plotly_light(fig_fc, 340)
            fig_fc.update_layout(yaxis_title="Orders per day", legend=dict(orientation="h", y=1.10))
            st.plotly_chart(fig_fc, use_container_width=True, config=PLOTLY_CONFIG)

        if "bonus_4wk_weekly_forecast" in tables:
            wf = tables["bonus_4wk_weekly_forecast"].copy()
            wf_show = pd.DataFrame({
                "Week": "W" + wf["week_num"].astype(str),
                "Dates": wf["date_range"],
                "Forecast Orders": wf["forecast_orders"].round(0).astype(int),
                "Orders/Store-Night": wf["orders_per_store_night"].round(1),
                "Profit As-Is ₹": wf["est_cm_status_quo"].round(0).astype(int),
                "Profit Without Free Del. ₹": wf["est_cm_end_free_delivery"].round(0).astype(int),
            })
            st.dataframe(wf_show, use_container_width=True, hide_index=True)

    st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        card_header("users", "Daytime Habit Check", "Do night buyers order more during the day?", icon_bg="#eff6ff", icon_color="#2563eb")
        st.markdown(
            f'<div class="takeaway-banner">'
            f'<div class="takeaway-icon">{lucide_svg("lightbulb", "#059669", 16)}</div>'
            f'<div><b>No daytime bonus.</b> Night buyers and non-night buyers place almost the exact same number of daytime orders across every spending tier (DiD −0.053, p = 0.089).</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        if "bonus_day_halo_stratified" in tables:
            st.dataframe(tables["bonus_day_halo_stratified"].round(3), use_container_width=True, hide_index=True)

        with st.expander("See all 12 competition business questions"):
            if "m3_12_questions" in tables:
                q_df = tables["m3_12_questions"].copy()
                q_df.columns = ["#", "Question", "Answer"]
                st.dataframe(q_df, use_container_width=True, hide_index=True)

# ===========================================================================
# PAGE 5: ASK DATA — INTELLIGENT CONVERSATIONAL AI BUSINESS ANALYST
# ===========================================================================
elif active_page == "Ask Data":
    llm_ready = bool(get_openai_api_key())
    engine_badge_txt = "OpenAI + Verified Data" if llm_ready else "Verified Local Data Engine"

    st.markdown(
        f'<div class="ask-hero">'
        f'<div class="ask-hero-top">'
        f'<div class="ask-hero-title">{lucide_svg("sparkles", "#e11d48", 22)}Ask Your Business Anything</div>'
        f'<div class="engine-badge">{lucide_svg("shield-check", "#059669", 14)}{engine_badge_txt}</div>'
        f'</div>'
        f'<div class="ask-hero-sub">Your intelligent AI-powered business analyst. Explore performance, discover opportunities, and make better business decisions.</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Controls row: Scope selector + Clear conversation
    ctrl_l, ctrl_m, ctrl_r = st.columns([1.8, 1.5, 0.7])
    with ctrl_l:
        scope_mode = st.radio(
            "Analysis scope",
            ["Use current sidebar filters", "Use full post-launch dataset"],
            horizontal=True,
            label_visibility="collapsed",
        )
        use_sidebar_filters = scope_mode == "Use current sidebar filters"
    with ctrl_m:
        st.caption(
            f"Active memory: city = **{st.session_state['ask_ctx'].get('last_city') or 'none'}**, "
            f"store = **{st.session_state['ask_ctx'].get('last_store') or 'none'}**, "
            f"turns = **{st.session_state['ask_ctx'].get('turns', 0)}**"
        )
    with ctrl_r:
        if st.button("Clear chat", use_container_width=True):
            st.session_state["chat_messages"] = []
            st.session_state["ask_ctx"] = init_context()
            st.rerun()

    # Optional starter prompts (never restricts free text!)
    starters = [
        "Which city has the lowest night profitability?",
        "Why is Hyderabad losing money?",
        "Compare free delivery vs paid fee",
        "Which time slots are unprofitable?",
    ]
    clicked_starter = None
    if len(st.session_state["chat_messages"]) == 0:
        st.caption("Optional starter questions — or type any question of your own below:")
        scols = st.columns(4)
        for i, (scol, sp) in enumerate(zip(scols, starters)):
            with scol:
                if i == 0:
                    st.markdown('<span class="zn-chip-anchor" style="display:none;"></span>', unsafe_allow_html=True)
                if st.button(sp, key=f"starter_{i}", use_container_width=True):
                    clicked_starter = sp

    # Conversation History
    for msg in st.session_state["chat_messages"]:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="msg-user-wrap"><div class="msg-user-bubble">{html.escape(msg["content"])}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            with st.container(border=True):
                st.markdown(
                    f'<div class="msg-ai-hdr">'
                    f'<span class="msg-ai-role">{lucide_svg("sparkles", "#e11d48", 15)}Zippto AI Analyst</span>'
                    f'<span class="msg-scope">{html.escape(msg.get("scope", "Dataset"))} · {html.escape(msg.get("engine", "Data Engine"))}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(msg["content"])
                if msg.get("table") is not None and len(msg["table"]) > 0:
                    st.dataframe(msg["table"], use_container_width=True, hide_index=True)
                if msg.get("chart") is not None:
                    st.plotly_chart(msg["chart"], use_container_width=True, config=PLOTLY_CONFIG)

    # Large free-text input bar + Send button with Lucide send icon
    st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
    with st.form("ask_data_form", clear_on_submit=True):
        st.markdown('<span class="zn-send-anchor" style="display:none;"></span>', unsafe_allow_html=True)
        in_col, btn_col = st.columns([5.3, 0.95])
        with in_col:
            typed_q = st.text_input(
                "Ask a business question",
                placeholder="Ask anything — e.g. 'Compare Mumbai and Bengaluru on night orders, then explain why'",
                label_visibility="collapsed",
            )
        with btn_col:
            submitted = st.form_submit_button("Send", use_container_width=True, type="primary")

    user_query = clicked_starter or (typed_q.strip() if (submitted and typed_q.strip()) else None)
    if user_query:
        st.session_state["chat_messages"].append({"role": "user", "content": user_query})
        with st.spinner("Analyzing actual Zippto data..."):
            res = ask_business_analyst(
                question=user_query,
                full_df=df,
                filtered_df=fdf,
                stores=stores,
                tables=tables,
                active_filters=active_filters,
                ctx=st.session_state["ask_ctx"],
                history=st.session_state["chat_messages"],
                use_sidebar_filters=use_sidebar_filters,
            )
        st.session_state["ask_ctx"] = res["ctx"]
        st.session_state["chat_messages"].append({
            "role": "assistant",
            "content": res["content"],
            "table": res["table"],
            "chart": res["chart"],
            "scope": res["scope_label"],
            "engine": res["engine"],
        })
        st.rerun()

    with st.expander("About the AI engine & optional OpenAI API setup"):
        if llm_ready:
            st.success("OpenAI API key detected. Compact verified facts (never the raw 316,981-row dataset) are used to refine explanations.")
        else:
            st.info(
                "Running in **Verified Local Data Engine** mode — every answer is computed directly from the 316,981 cleaned orders with "
                "conversational follow-up memory and zero fabricated numbers (no API key required).\n\n"
                "To enable optional OpenAI phrasing, add `OPENAI_API_KEY = \"sk-...\"` in `.streamlit/secrets.toml` or Streamlit Cloud Secrets."
            )
