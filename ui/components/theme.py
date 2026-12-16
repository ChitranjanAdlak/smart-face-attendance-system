"""Centralized dark theme tokens, CSS injection, background handling, and Plotly styling."""

import base64
import html
from pathlib import Path
import streamlit as st

COLORS = {
    "bg_main": "#0B1120",
    "bg_sidebar": "#111827",
    "bg_card": "#172033",
    "bg_card_glass": "rgba(23, 32, 51, 0.84)",
    "bg_input": "#0F172A",
    "primary": "#3B82F6",
    "accent": "#06B6D4",
    "violet": "#8B5CF6",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "border": "#263449",
}

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

_GLOBAL_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {{
    --sas-bg-main: {COLORS["bg_main"]};
    --sas-bg-sidebar: {COLORS["bg_sidebar"]};
    --sas-bg-card: {COLORS["bg_card"]};
    --sas-bg-card-glass: {COLORS["bg_card_glass"]};
    --sas-bg-input: {COLORS["bg_input"]};
    --sas-primary: {COLORS["primary"]};
    --sas-accent: {COLORS["accent"]};
    --sas-violet: {COLORS["violet"]};
    --sas-success: {COLORS["success"]};
    --sas-warning: {COLORS["warning"]};
    --sas-danger: {COLORS["danger"]};
    --sas-text-primary: {COLORS["text_primary"]};
    --sas-text-secondary: {COLORS["text_secondary"]};
    --sas-border: {COLORS["border"]};
    --sas-radius-sm: 8px;
    --sas-radius-md: 12px;
    --sas-radius-lg: 16px;
    --sas-shadow: 0 6px 24px rgba(2, 6, 23, 0.42);
    --sas-shadow-hover: 0 12px 30px rgba(2, 6, 23, 0.58);
    --sas-transition: all 0.22s cubic-bezier(0.4, 0, 0.2, 1);
}}

/* Custom Dark Scrollbar */
::-webkit-scrollbar {{
    width: 8px;
    height: 8px;
}}
::-webkit-scrollbar-track {{
    background: var(--sas-bg-main);
}}
::-webkit-scrollbar-thumb {{
    background: var(--sas-border);
    border-radius: 999px;
}}
::-webkit-scrollbar-thumb:hover {{
    background: var(--sas-primary);
}}

/* Global App Canvas & Typography */
html, body, .stApp, [data-testid="stAppViewContainer"] {{
    background-color: var(--sas-bg-main) !important;
    color: var(--sas-text-primary) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}}

[data-testid="stHeader"] {{
    background-color: rgba(11, 17, 32, 0.78) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(38, 52, 73, 0.85);
}}

[data-testid="stMainBlockContainer"],
.block-container {{
    padding-top: 1.75rem !important;
    padding-bottom: 2.75rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    max-width: 1440px !important;
}}

h1, h2, h3, h4, h5, h6 {{
    color: var(--sas-text-primary) !important;
    letter-spacing: -0.015em;
    font-weight: 600;
}}

p, span, label, .stCaption, [data-testid="stCaptionContainer"] {{
    color: var(--sas-text-secondary);
}}

hr, [data-testid="stDivider"] {{
    border-color: rgba(38, 52, 73, 0.85) !important;
    margin: 1.3rem 0 !important;
}}

/* Sidebar & Multipage Navigation */
[data-testid="stSidebar"] {{
    background-color: rgba(17, 24, 39, 0.96) !important;
    backdrop-filter: blur(12px);
    border-right: 1px solid var(--sas-border) !important;
}}

[data-testid="stSidebar"] > div:first-child {{
    background-color: transparent !important;
}}

[data-testid="stSidebarNav"] {{
    padding-top: 0.65rem !important;
    padding-bottom: 0.85rem !important;
    border-bottom: 1px solid var(--sas-border);
    margin-bottom: 0.85rem;
}}

[data-testid="stSidebarNav"]::before {{
    content: "WORKSPACE NAVIGATION";
    display: block;
    padding: 0 1.15rem 0.45rem 1.15rem;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #64748B;
}}

[data-testid="stSidebarNav"] ul {{
    padding: 0 0.65rem !important;
    gap: 0.28rem;
}}

[data-testid="stSidebarNavLink"] {{
    border-radius: var(--sas-radius-sm) !important;
    padding: 0.58rem 0.9rem !important;
    margin: 0.1rem 0 !important;
    color: var(--sas-text-secondary) !important;
    border: 1px solid transparent !important;
    transition: var(--sas-transition) !important;
    text-transform: capitalize;
}}

[data-testid="stSidebarNavLink"] span {{
    color: inherit !important;
    font-size: 0.9rem !important;
    font-weight: 500 !important;
}}

[data-testid="stSidebarNavLink"]:hover {{
    background-color: rgba(59, 130, 246, 0.12) !important;
    border-color: rgba(59, 130, 246, 0.28) !important;
    color: var(--sas-text-primary) !important;
    transform: translateX(2px);
}}

[data-testid="stSidebarNavLink"][aria-current="page"] {{
    background: linear-gradient(90deg, rgba(59, 130, 246, 0.22) 0%, rgba(6, 182, 212, 0.1) 100%) !important;
    border: 1px solid rgba(59, 130, 246, 0.45) !important;
    border-left: 3px solid var(--sas-accent) !important;
    color: var(--sas-text-primary) !important;
    box-shadow: 0 4px 14px rgba(59, 130, 246, 0.16);
}}

[data-testid="stSidebarNavLink"][aria-current="page"] span {{
    font-weight: 600 !important;
    color: var(--sas-text-primary) !important;
}}

.sas-sidebar-brand {{
    background: linear-gradient(135deg, rgba(23, 32, 51, 0.95) 0%, rgba(15, 23, 42, 0.95) 100%);
    border: 1px solid var(--sas-border);
    border-radius: var(--sas-radius-md);
    padding: 0.95rem 1rem;
    margin: 0.35rem 0 0.75rem 0;
    box-shadow: var(--sas-shadow);
}}

.sas-sidebar-brand-row {{
    display: flex;
    align-items: center;
    gap: 0.72rem;
}}

.sas-sidebar-title {{
    color: var(--sas-text-primary);
    font-size: 0.9rem;
    font-weight: 700;
    line-height: 1.25;
}}

.sas-sidebar-sub {{
    color: var(--sas-accent);
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    margin-top: 0.15rem;
}}

.sas-sidebar-footer {{
    background-color: rgba(23, 32, 51, 0.72);
    border: 1px solid var(--sas-border);
    border-radius: var(--sas-radius-sm);
    padding: 0.8rem 0.9rem;
    margin-top: 0.75rem;
    font-size: 0.78rem;
    color: var(--sas-text-secondary);
    line-height: 1.48;
}}

.sas-sidebar-dot {{
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background-color: var(--sas-success);
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.75);
    margin-right: 7px;
}}

/* Hero Banner & Page Header */
.sas-hero-banner {{
    position: relative;
    background-color: var(--sas-bg-card-glass);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(59, 130, 246, 0.28);
    border-radius: var(--sas-radius-lg);
    padding: 2rem 1.85rem;
    margin-bottom: 1.45rem;
    box-shadow: var(--sas-shadow);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.25rem;
    flex-wrap: wrap;
    min-height: 162px;
}}

.sas-hero-content {{
    position: relative;
    z-index: 2;
    max-width: 740px;
}}

.sas-hero-kicker {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background-color: rgba(6, 182, 212, 0.14);
    border: 1px solid rgba(6, 182, 212, 0.38);
    color: #67E8F9;
    border-radius: 999px;
    padding: 0.3rem 0.82rem;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-bottom: 0.8rem;
}}

.sas-hero-title {{
    color: var(--sas-text-primary);
    font-size: 1.98rem;
    font-weight: 700;
    line-height: 1.18;
    letter-spacing: -0.02em;
    margin: 0;
}}

.sas-hero-subtitle {{
    color: #CBD5E1;
    font-size: 0.95rem;
    margin-top: 0.48rem;
    line-height: 1.48;
}}

.sas-hero-meta {{
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
}}

.sas-page-header {{
    background-color: var(--sas-bg-card-glass);
    backdrop-filter: blur(12px);
    border: 1px solid var(--sas-border);
    border-radius: var(--sas-radius-lg);
    padding: 1.35rem 1.55rem;
    margin-bottom: 1.4rem;
    box-shadow: var(--sas-shadow);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    overflow: hidden;
}}

.sas-page-header-main {{
    display: flex;
    align-items: center;
    gap: 0.95rem;
}}

.sas-page-title {{
    color: var(--sas-text-primary);
    font-size: 1.48rem;
    font-weight: 700;
    line-height: 1.2;
    margin: 0;
}}

.sas-page-subtitle {{
    color: #CBD5E1;
    font-size: 0.88rem;
    margin-top: 0.28rem;
}}

.sas-header-badge {{
    background-color: rgba(6, 182, 212, 0.14);
    color: #67E8F9;
    border: 1px solid rgba(6, 182, 212, 0.35);
    border-radius: 999px;
    padding: 0.34rem 0.82rem;
    font-size: 0.76rem;
    font-weight: 600;
    white-space: nowrap;
    box-shadow: 0 0 14px rgba(6, 182, 212, 0.16);
}}

.sas-section-header {{
    margin: 0.35rem 0 0.9rem 0;
}}

.sas-section-title-row {{
    display: flex;
    align-items: center;
    gap: 0.6rem;
}}

.sas-section-title {{
    color: var(--sas-text-primary);
    font-size: 1.08rem;
    font-weight: 600;
}}

.sas-section-sub {{
    color: var(--sas-text-secondary);
    font-size: 0.82rem;
    margin-top: 0.2rem;
}}

/* Reusable Metric Cards */
.sas-metric-card {{
    background-color: var(--sas-bg-card-glass);
    backdrop-filter: blur(12px);
    border: 1px solid var(--sas-border);
    border-top: 3px solid var(--sas-primary);
    border-radius: var(--sas-radius-md);
    padding: 1.15rem 1.22rem;
    box-shadow: var(--sas-shadow);
    transition: var(--sas-transition);
    margin-bottom: 0.65rem;
}}

.sas-metric-card:hover {{
    transform: translateY(-3px);
    border-color: rgba(59, 130, 246, 0.55);
    box-shadow: var(--sas-shadow-hover);
}}

.sas-metric-card.accent-blue {{ border-top-color: var(--sas-primary); }}
.sas-metric-card.accent-cyan {{ border-top-color: var(--sas-accent); }}
.sas-metric-card.accent-success {{ border-top-color: var(--sas-success); }}
.sas-metric-card.accent-warning {{ border-top-color: var(--sas-warning); }}
.sas-metric-card.accent-danger {{ border-top-color: var(--sas-danger); }}
.sas-metric-card.accent-violet {{ border-top-color: var(--sas-violet); }}

.sas-metric-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
}}

.sas-metric-label {{
    color: var(--sas-text-secondary);
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}}

.sas-metric-value {{
    color: var(--sas-text-primary);
    font-size: 1.9rem;
    font-weight: 700;
    line-height: 1.2;
    margin-top: 0.6rem;
}}

.sas-metric-delta {{
    color: var(--sas-text-secondary);
    font-size: 0.78rem;
    margin-top: 0.35rem;
}}

/* Native Streamlit Metric fallback styling */
[data-testid="stMetric"] {{
    background-color: var(--sas-bg-card-glass) !important;
    backdrop-filter: blur(12px);
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-md) !important;
    padding: 0.95rem 1.1rem !important;
    box-shadow: var(--sas-shadow);
    transition: var(--sas-transition);
}}

[data-testid="stMetric"]:hover {{
    border-color: rgba(59, 130, 246, 0.5) !important;
}}

[data-testid="stMetricLabel"] p {{
    color: var(--sas-text-secondary) !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}}

[data-testid="stMetricValue"] {{
    color: var(--sas-text-primary) !important;
    font-weight: 700 !important;
}}

/* Forms */
[data-testid="stForm"] {{
    background-color: var(--sas-bg-card-glass) !important;
    backdrop-filter: blur(12px);
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-md) !important;
    padding: 1.25rem !important;
    box-shadow: var(--sas-shadow);
}}

/* Inputs, Selectboxes, Date Pickers */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTextArea"] textarea {{
    background-color: rgba(15, 23, 42, 0.92) !important;
    color: var(--sas-text-primary) !important;
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-sm) !important;
    transition: var(--sas-transition) !important;
}}

[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stDateInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {{
    border-color: var(--sas-primary) !important;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25) !important;
}}

[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {{
    background-color: rgba(15, 23, 42, 0.92) !important;
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-sm) !important;
    color: var(--sas-text-primary) !important;
    transition: var(--sas-transition) !important;
}}

[data-testid="stSelectbox"] [data-baseweb="select"] > div:hover {{
    border-color: rgba(59, 130, 246, 0.65) !important;
}}

[data-testid="stWidgetLabel"] p {{
    color: var(--sas-text-primary) !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
}}

/* Buttons */
[data-testid="stButton"] button,
[data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button {{
    border-radius: var(--sas-radius-sm) !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    padding: 0.52rem 1.05rem !important;
    transition: var(--sas-transition) !important;
    border: 1px solid var(--sas-border) !important;
}}

[data-testid="stButton"] button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {{
    background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%) !important;
    border-color: rgba(96, 165, 250, 0.45) !important;
    color: var(--sas-text-primary) !important;
    box-shadow: 0 4px 14px rgba(59, 130, 246, 0.28);
}}

[data-testid="stButton"] button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {{
    background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(59, 130, 246, 0.42);
}}

[data-testid="stButton"] button[kind="secondary"],
[data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button[kind="secondary"] {{
    background-color: var(--sas-bg-card-glass) !important;
    border-color: var(--sas-border) !important;
    color: var(--sas-text-primary) !important;
}}

[data-testid="stButton"] button[kind="secondary"]:hover,
[data-testid="stDownloadButton"] button:hover,
[data-testid="stFormSubmitButton"] button[kind="secondary"]:hover {{
    background-color: #1E293B !important;
    border-color: var(--sas-accent) !important;
    color: var(--sas-text-primary) !important;
    transform: translateY(-1px);
}}

/* DataFrames & Tables */
[data-testid="stDataFrame"] {{
    background-color: var(--sas-bg-card-glass) !important;
    backdrop-filter: blur(12px);
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-md) !important;
    padding: 0.3rem !important;
    box-shadow: var(--sas-shadow);
    overflow: hidden;
}}

[data-testid="stTable"] table {{
    background-color: var(--sas-bg-card-glass) !important;
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-md) !important;
    color: var(--sas-text-primary) !important;
}}

/* Tabs */
[data-testid="stTabs"] [role="tablist"] {{
    gap: 0.45rem;
    border-bottom: 1px solid var(--sas-border);
    padding-bottom: 0.25rem;
}}

[data-testid="stTabs"] button[role="tab"] {{
    background-color: transparent !important;
    color: var(--sas-text-secondary) !important;
    border-radius: var(--sas-radius-sm) var(--sas-radius-sm) 0 0 !important;
    padding: 0.55rem 1.05rem !important;
    font-weight: 500 !important;
    transition: var(--sas-transition) !important;
}}

[data-testid="stTabs"] button[role="tab"]:hover {{
    color: var(--sas-text-primary) !important;
    background-color: rgba(59, 130, 246, 0.1) !important;
}}

[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
    color: var(--sas-text-primary) !important;
    background-color: rgba(59, 130, 246, 0.16) !important;
    border-bottom: 2px solid var(--sas-accent) !important;
    font-weight: 600 !important;
}}

/* Camera Interfaces & Preview Frames */
.sas-camera-panel {{
    background-color: var(--sas-bg-card-glass);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(6, 182, 212, 0.3);
    border-radius: var(--sas-radius-md);
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.85rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    box-shadow: var(--sas-shadow);
}}

.sas-camera-panel-left {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
}}

.sas-camera-title {{
    color: var(--sas-text-primary);
    font-size: 0.95rem;
    font-weight: 600;
}}

.sas-camera-meta {{
    color: var(--sas-text-secondary);
    font-size: 0.79rem;
    margin-top: 0.1rem;
}}

.sas-slot-status {{
    background-color: var(--sas-bg-card-glass);
    backdrop-filter: blur(10px);
    border: 1px solid var(--sas-border);
    border-radius: var(--sas-radius-sm);
    padding: 0.5rem 0.7rem;
    margin-bottom: 0.45rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.78rem;
    font-weight: 600;
    transition: var(--sas-transition);
}}

.sas-slot-status.ready {{
    border-color: rgba(16, 185, 129, 0.5);
    color: #34D399;
    background-color: rgba(16, 185, 129, 0.1);
}}

.sas-slot-status.active {{
    border-color: rgba(6, 182, 212, 0.55);
    color: #22D3EE;
    background-color: rgba(6, 182, 212, 0.12);
}}

.sas-slot-status.pending {{
    border-color: var(--sas-border);
    color: var(--sas-text-secondary);
}}

[data-testid="stCameraInput"] {{
    background-color: var(--sas-bg-card-glass) !important;
    backdrop-filter: blur(12px);
    border: 1px solid rgba(6, 182, 212, 0.35) !important;
    border-radius: var(--sas-radius-md) !important;
    padding: 0.75rem !important;
    box-shadow: var(--sas-shadow);
    transition: var(--sas-transition);
}}

[data-testid="stCameraInput"]:hover {{
    border-color: rgba(6, 182, 212, 0.7) !important;
}}

[data-testid="stCameraInput"] video,
[data-testid="stCameraInput"] img {{
    border-radius: var(--sas-radius-sm) !important;
    border: 1px solid var(--sas-border) !important;
}}

[data-testid="stCameraInput"] button {{
    background: linear-gradient(135deg, #3B82F6 0%, #06B6D4 100%) !important;
    color: var(--sas-text-primary) !important;
    border: none !important;
    border-radius: var(--sas-radius-sm) !important;
    font-weight: 600 !important;
    transition: var(--sas-transition) !important;
}}

[data-testid="stCameraInput"] button:hover {{
    opacity: 0.95;
    transform: translateY(-1px);
}}

[data-testid="stImage"] img {{
    border-radius: var(--sas-radius-md) !important;
    border: 1px solid var(--sas-border) !important;
    box-shadow: var(--sas-shadow);
}}

/* Plotly Chart Container */
[data-testid="stPlotlyChart"] {{
    background-color: var(--sas-bg-card-glass) !important;
    backdrop-filter: blur(12px);
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-md) !important;
    padding: 0.7rem 0.7rem 0.3rem 0.7rem !important;
    box-shadow: var(--sas-shadow);
    transition: var(--sas-transition);
}}

[data-testid="stPlotlyChart"]:hover {{
    border-color: rgba(59, 130, 246, 0.5) !important;
}}

/* Alerts & Progress */
[data-testid="stAlert"] {{
    background-color: var(--sas-bg-card-glass) !important;
    backdrop-filter: blur(10px);
    border: 1px solid var(--sas-border) !important;
    border-radius: var(--sas-radius-sm) !important;
    color: var(--sas-text-primary) !important;
}}

[data-testid="stProgress"] > div > div > div {{
    background: linear-gradient(90deg, #3B82F6 0%, #06B6D4 100%) !important;
}}

/* Live Face Recognition Scanner HUD (Dashboard Hero) */
@keyframes sasScanSweep {{
    0% {{ top: 14%; opacity: 0.2; }}
    50% {{ top: 82%; opacity: 0.95; }}
    100% {{ top: 14%; opacity: 0.2; }}
}}

@keyframes sasHudSpin {{
    0% {{ transform: rotate(0deg); }}
    100% {{ transform: rotate(360deg); }}
}}

@keyframes sasLiveBlink {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50% {{ opacity: 0.35; transform: scale(0.82); }}
}}

@keyframes sasNodePulse {{
    0%, 100% {{ opacity: 0.55; r: 2.3; }}
    50% {{ opacity: 1; r: 3.4; }}
}}

@keyframes sasFaceFloat3D {{
    0%, 100% {{
        transform: perspective(680px) rotateY(-12deg) rotateX(6deg) translateY(0px);
    }}
    50% {{
        transform: perspective(680px) rotateY(12deg) rotateX(-5deg) translateY(-4px);
    }}
}}

@keyframes sasOrbit3D {{
    0% {{ transform: rotateX(68deg) rotateZ(0deg); }}
    100% {{ transform: rotateX(68deg) rotateZ(360deg); }}
}}

.sas-scanner-hud {{
    position: relative;
    z-index: 2;
    width: 100%;
    max-width: 320px;
    margin: 0 auto 0.5rem auto;
    background: linear-gradient(155deg, rgba(15, 23, 42, 0.94) 0%, rgba(17, 24, 39, 0.88) 100%);
    border: 1px solid rgba(6, 182, 212, 0.48);
    border-radius: 16px;
    padding: 0.78rem 0.9rem;
    box-shadow:
        0 14px 32px rgba(2, 6, 23, 0.65),
        0 0 28px rgba(6, 182, 212, 0.22),
        inset 0 1px 0 rgba(103, 232, 249, 0.22);
    backdrop-filter: blur(12px);
    flex-shrink: 0;
    transition: var(--sas-transition);
}}

.sas-scanner-hud:hover {{
    border-color: rgba(34, 211, 238, 0.85);
    box-shadow:
        0 18px 36px rgba(2, 6, 23, 0.75),
        0 0 34px rgba(6, 182, 212, 0.36);
    transform: translateY(-2px);
}}

.sas-hud-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: #67E8F9;
    margin-bottom: 0.5rem;
}}

.sas-hud-live {{
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
}}

.sas-live-dot {{
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background-color: #10B981;
    box-shadow: 0 0 8px #10B981;
    animation: sasLiveBlink 1.3s ease-in-out infinite;
}}

.sas-hud-viewport {{
    position: relative;
    height: 126px;
    border-radius: 12px;
    background: radial-gradient(circle at 50% 42%, rgba(6, 182, 212, 0.22) 0%, rgba(15, 23, 42, 0.95) 75%);
    border: 1px solid rgba(38, 52, 73, 0.95);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    perspective: 700px;
}}

.sas-hud-ring {{
    position: absolute;
    width: 102px;
    height: 102px;
    border-radius: 999px;
    border: 1.5px dashed rgba(6, 182, 212, 0.5);
    animation: sasHudSpin 14s linear infinite;
}}

.sas-hud-orbit-3d {{
    position: absolute;
    width: 118px;
    height: 118px;
    border-radius: 999px;
    border: 1.5px solid rgba(59, 130, 246, 0.55);
    box-shadow: 0 0 14px rgba(59, 130, 246, 0.32);
    animation: sasOrbit3D 6s linear infinite;
}}

.sas-face-3d-stage {{
    position: relative;
    z-index: 2;
    transform-style: preserve-3d;
    animation: sasFaceFloat3D 4.5s ease-in-out infinite;
    filter: drop-shadow(0 8px 16px rgba(6, 182, 212, 0.38));
}}

.sas-hud-scanline {{
    position: absolute;
    left: 10%;
    right: 10%;
    height: 2px;
    z-index: 3;
    background: linear-gradient(90deg, transparent 0%, #06B6D4 35%, #67E8F9 50%, #06B6D4 65%, transparent 100%);
    box-shadow: 0 0 12px rgba(6, 182, 212, 0.9);
    animation: sasScanSweep 2.6s ease-in-out infinite;
}}

.sas-hud-node {{
    animation: sasNodePulse 1.8s ease-in-out infinite;
}}

.sas-hud-footer {{
    margin-top: 0.5rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.69rem;
    color: var(--sas-text-secondary);
}}

.sas-hud-match {{
    color: #34D399;
    font-weight: 700;
}}

/* Responsive Adjustments (Tablet & Mobile Phones) */
@media (max-width: 992px) {{
    [data-testid="stMainBlockContainer"],
    .block-container {{
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        padding-top: 1.15rem !important;
    }}

    .sas-page-header {{
        padding: 1rem 1.05rem;
    }}

    .sas-page-title {{
        font-size: 1.24rem;
    }}

    .sas-hero-banner {{
        padding: 1.3rem 1.15rem;
        min-height: 120px;
    }}

    .sas-hero-title {{
        font-size: 1.45rem;
    }}

    .sas-metric-value {{
        font-size: 1.55rem;
    }}
}}

@media (max-width: 768px) {{
    .stApp, [data-testid="stAppViewContainer"] {{
        background-attachment: scroll !important;
    }}

    [data-testid="stTabs"] [role="tablist"] {{
        flex-wrap: wrap !important;
        gap: 0.35rem !important;
    }}

    [data-testid="stTabs"] button[role="tab"] {{
        padding: 0.55rem 0.8rem !important;
        font-size: 0.84rem !important;
        min-height: 42px !important;
    }}

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button {{
        min-height: 44px !important;
        font-size: 0.92rem !important;
    }}

    [data-testid="stCameraInput"] video,
    [data-testid="stCameraInput"] img {{
        max-height: 60vh !important;
        width: 100% !important;
        object-fit: cover !important;
    }}
}}

@media (max-width: 640px) {{
    [data-testid="stMainBlockContainer"],
    .block-container {{
        padding-left: 0.72rem !important;
        padding-right: 0.72rem !important;
    }}

    [data-testid="stHorizontalBlock"] {{
        flex-direction: column !important;
        gap: 0.75rem !important;
    }}

    [data-testid="stColumn"] {{
        width: 100% !important;
        flex: 1 1 100% !important;
    }}

    .sas-page-header {{
        flex-direction: column;
        align-items: flex-start;
    }}

    .sas-hero-banner {{
        padding: 1.1rem 1rem;
    }}

    .sas-hero-title {{
        font-size: 1.28rem;
    }}

    .sas-hero-subtitle {{
        font-size: 0.86rem;
    }}

    .sas-scanner-hud {{
        max-width: 100%;
    }}

    .sas-camera-panel {{
        flex-direction: column;
        align-items: flex-start;
    }}
}}
</style>
"""


def inject_global_css() -> None:
    """Inject the centralized Smart Face Attendance System stylesheet."""
    st.markdown(_GLOBAL_CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def encode_image_base64(image_path: str) -> str:
    """Read and base64-encode a local image file for CSS background usage."""
    path = Path(image_path)
    if not path.exists():
        return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def apply_page_background(image_path: Path) -> None:
    """Apply a dark-scrimmed biometric background image to the page canvas."""
    encoded = encode_image_base64(str(image_path))
    if not encoded:
        return

    ext = image_path.suffix.lstrip(".").lower() or "jpeg"
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    st.markdown(
        f"""
        <style>
        .stApp, [data-testid="stAppViewContainer"] {{
            background-image:
                linear-gradient(135deg, rgba(11, 17, 32, 0.80) 0%, rgba(11, 17, 32, 0.89) 55%, rgba(11, 17, 32, 0.94) 100%),
                url("data:image/{mime};base64,{encoded}") !important;
            background-size: cover !important;
            background-position: right center !important;
            background-attachment: fixed !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_page(
    page_title: str,
    page_icon: str = "🛡️",
    show_sidebar_brand: bool = True,
    bg_image: str = "dashboard_hero.jpg",
    require_admin: bool = True,
) -> Path:
    """Configure page metadata, inject shared CSS, enforce auth, and render sidebar."""
    st.set_page_config(
        page_title=f"{page_title} | Smart Face Attendance System",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="auto",
    )
    inject_global_css()

    bg_path = ASSETS_DIR / bg_image if bg_image else None
    if bg_path is not None and bg_path.exists():
        apply_page_background(bg_path)

    if show_sidebar_brand:
        from ui.components.cards import render_sidebar_branding
        render_sidebar_branding()

    if require_admin:
        from ui.components.auth import require_admin_access
        if not require_admin_access():
            st.stop()

    return bg_path


def style_plotly_chart(fig, title: str = None, height: int = 360):
    """Apply consistent dark navy styling to Plotly figures."""
    title_config = (
        {"text": html.escape(title), "font": {"size": 15, "color": COLORS["text_primary"]}}
        if title
        else None
    )
    fig.update_layout(
        template="plotly_dark",
        title=title_config,
        height=height,
        paper_bgcolor="rgba(23, 32, 51, 0.0)",
        plot_bgcolor="rgba(23, 32, 51, 0.0)",
        font={"color": COLORS["text_primary"], "family": "Inter, sans-serif", "size": 12},
        margin={"l": 20, "r": 20, "t": 48 if title else 24, "b": 24},
        hoverlabel={
            "bgcolor": COLORS["bg_sidebar"],
            "bordercolor": COLORS["border"],
            "font": {"color": COLORS["text_primary"], "size": 12},
        },
        xaxis={
            "gridcolor": COLORS["border"],
            "linecolor": COLORS["border"],
            "tickfont": {"color": COLORS["text_secondary"]},
            "title_font": {"color": COLORS["text_secondary"]},
            "zerolinecolor": COLORS["border"],
        },
        yaxis={
            "gridcolor": COLORS["border"],
            "linecolor": COLORS["border"],
            "tickfont": {"color": COLORS["text_secondary"]},
            "title_font": {"color": COLORS["text_secondary"]},
            "zerolinecolor": COLORS["border"],
        },
        legend={
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"color": COLORS["text_secondary"]},
        },
    )
    return fig
