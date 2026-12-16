"""Reusable UI card, hero banner, header, sidebar, and formatting components."""

import html
import math
from pathlib import Path
import pandas as pd
import streamlit as st

from ui.components.icons import get_svg_icon, render_icon_badge
from ui.components.theme import encode_image_base64


def format_time_value(value, default: str = "") -> str:
    """Format SQL TIME / timedelta values into HH:MM:SS strings safely (handles None/NaT)."""
    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
    except Exception:
        pass
    if hasattr(value, "total_seconds"):
        total_seconds = value.total_seconds()
        if math.isnan(total_seconds):
            return default
        hours, remainder = divmod(int(total_seconds), 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return str(value)


def _build_card_bg_style(image_path: Path = None) -> str:
    """Build inline CSS background-image style with a dark gradient scrim."""
    if image_path is None:
        return ""
    encoded = encode_image_base64(str(image_path))
    if not encoded:
        return ""
    ext = image_path.suffix.lstrip(".").lower() or "jpeg"
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    return (
        "style=\""
        "background-image: linear-gradient(90deg, rgba(11, 17, 32, 0.94) 0%, "
        "rgba(17, 24, 39, 0.80) 56%, rgba(23, 32, 51, 0.34) 100%), "
        f"url('data:image/{mime};base64,{encoded}'); "
        "background-size: cover; background-position: right center;\""
    )


def render_sidebar_branding() -> None:
    """Render unified Smart Face Attendance System branding and session controls."""
    brand_icon = render_icon_badge("brand_face", accent="cyan", size=20, box_size=38)
    is_admin = bool(st.session_state.get("is_admin_authenticated", False))
    admin_user = st.session_state.get("admin_username", "admin")

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sas-sidebar-brand">
                <div class="sas-sidebar-brand-row">
                    {brand_icon}
                    <div>
                        <div class="sas-sidebar-title">Smart Face Attendance</div>
                        <div class="sas-sidebar-sub">AI Biometric Suite</div>
                    </div>
                </div>
            </div>
            <div class="sas-sidebar-footer">
                <div><span class="sas-sidebar-dot"></span><strong>{"Admin: " + html.escape(str(admin_user)) if is_admin else "Kiosk / Guest Mode"}</strong></div>
                <div style="margin-top: 5px;">
                    {"Full workspace access unlocked." if is_admin else "Mark Attendance is open for employee check-ins. Sign in for Admin pages."}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if is_admin:
            st.write("")
            if st.button("🔓 Logout Admin", key="sidebar_admin_logout", width="stretch"):
                st.session_state.is_admin_authenticated = False
                st.session_state.pop("admin_username", None)
                st.rerun()


def _build_live_scanner_hud() -> str:
    """Return animated 3D holographic SVG + CSS live biometric scanner HUD markup."""
    return """
    <div class="sas-scanner-hud">
        <div class="sas-hud-header">
            <span class="sas-hud-live"><span class="sas-live-dot"></span>3D LIVE FACE AI</span>
            <span>TOUCH TO SCAN</span>
        </div>
        <div class="sas-hud-viewport">
            <div class="sas-hud-ring"></div>
            <div class="sas-hud-orbit-3d"></div>
            <div class="sas-hud-scanline"></div>
            <div class="sas-face-3d-stage">
                <svg width="104" height="104" viewBox="0 0 110 110" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <defs>
                        <radialGradient id="face3dGlow" cx="38%" cy="32%" r="65%">
                            <stop offset="0%" stop-color="#67E8F9" stop-opacity="0.55"/>
                            <stop offset="52%" stop-color="#06B6D4" stop-opacity="0.22"/>
                            <stop offset="100%" stop-color="#0F172A" stop-opacity="0.9"/>
                        </radialGradient>
                        <linearGradient id="meshRim" x1="20" y1="15" x2="90" y2="95" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#67E8F9"/>
                            <stop offset="50%" stop-color="#3B82F6"/>
                            <stop offset="100%" stop-color="#22D3EE"/>
                        </linearGradient>
                    </defs>
                    <path d="M18 32V20H30M80 20H92V32M92 78V90H80M30 90H18V78" stroke="#3B82F6" stroke-width="2.3" stroke-linecap="round"/>
                    <ellipse cx="55" cy="55" rx="26" ry="32" fill="url(#face3dGlow)" stroke="url(#meshRim)" stroke-width="1.8"/>
                    <ellipse cx="47" cy="40" rx="8" ry="5" fill="#FFFFFF" fill-opacity="0.16"/>
                    <path d="M55 24V87M32 52H78M37 39C44 43 66 43 73 39M38 69C46 74 64 74 72 69" stroke="#22D3EE" stroke-width="0.9" stroke-opacity="0.45"/>
                    <path d="M40 48H49M61 48H70M55 49V61M46 69C50 73 60 73 64 69" stroke="#A5F3FC" stroke-width="1.7" stroke-linecap="round"/>
                    <circle class="sas-hud-node" cx="44.5" cy="48" r="2.6" fill="#10B981"/>
                    <circle class="sas-hud-node" cx="65.5" cy="48" r="2.6" fill="#10B981"/>
                    <circle class="sas-hud-node" cx="55" cy="61" r="2.6" fill="#22D3EE"/>
                    <circle class="sas-hud-node" cx="46" cy="69" r="2.2" fill="#60A5FA"/>
                    <circle class="sas-hud-node" cx="64" cy="69" r="2.2" fill="#60A5FA"/>
                </svg>
            </div>
        </div>
        <div class="sas-hud-footer">
            <span>3D BIOMETRIC MESH</span>
            <span class="sas-hud-match">LIVE • READY</span>
        </div>
    </div>
    """


@st.dialog("📷 Mark Attendance?")
def _open_mark_attendance_prompt() -> None:
    """Confirm navigation to the Mark Attendance page when the 3D Live Face icon is tapped."""
    st.markdown(
        """
        <div style="text-align:center; padding: 0.25rem 0 0.65rem 0;">
            <div style="font-size: 1.05rem; font-weight: 600; color: #F8FAFC;">
                Ready to Mark Your Attendance?
            </div>
            <div style="font-size: 0.88rem; color: #94A3B8; margin-top: 0.35rem;">
                You will be asked to verify your <strong>Employee ID or Name</strong> before the camera opens.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    confirm_col, cancel_col = st.columns(2)
    with confirm_col:
        if st.button("✅ Yes, Mark Attendance", type="primary", width="stretch"):
            st.switch_page("pages/mark_attendance.py")
    with cancel_col:
        if st.button("Cancel", width="stretch"):
            st.rerun()


def render_interactive_3d_face_trigger(key_prefix: str = "dashboard") -> None:
    """Render the directly clickable 3D Live Face HUD (no extra button) and open prompt on tap."""
    from ui.components.face_3d_trigger import render_face_3d_trigger

    payload = render_face_3d_trigger(key=f"{key_prefix}_3d_face_icon")
    last_click_key = f"{key_prefix}_last_face_click"
    if isinstance(payload, dict) and payload.get("clickedAt"):
        clicked_at = payload["clickedAt"]
        if st.session_state.get(last_click_key) != clicked_at:
            st.session_state[last_click_key] = clicked_at
            _open_mark_attendance_prompt()


def render_hero_banner(
    title: str,
    subtitle: str,
    image_path: Path = None,
    kicker: str = None,
    badge: str = None,
    icon: str = "scan_face",
    accent: str = "cyan",
    show_live_hud: bool = False,
) -> None:
    """Render the top hero banner with dark-scrimmed backdrop and optional live scanner HUD."""
    bg_style = _build_card_bg_style(image_path)
    kicker_icon = get_svg_icon(icon, accent=accent, size=14)
    kicker_html = (
        f'<div class="sas-hero-kicker">{kicker_icon}<span>{html.escape(kicker)}</span></div>'
        if kicker
        else ""
    )
    badge_html = (
        f'<div class="sas-hero-meta"><div class="sas-header-badge">{html.escape(badge)}</div></div>'
        if badge and not show_live_hud
        else ""
    )
    hud_html = _build_live_scanner_hud() if show_live_hud else ""

    st.markdown(
        f"""
        <div class="sas-hero-banner" {bg_style}>
            <div class="sas-hero-content">
                {kicker_html}
                <div class="sas-hero-title">{html.escape(title)}</div>
                <div class="sas-hero-subtitle">{html.escape(subtitle)}</div>
            </div>
            {badge_html}
            {hud_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(
    title: str,
    subtitle: str,
    icon: str = "dashboard",
    badge: str = None,
    accent: str = "blue",
    image_path: Path = None,
) -> None:
    """Render a consistent enterprise page header card with color-coded SVG icon."""
    icon_badge = render_icon_badge(icon, accent=accent, size=22, box_size=46)
    bg_style = _build_card_bg_style(image_path)
    badge_html = (
        f'<div class="sas-header-badge">{html.escape(badge)}</div>'
        if badge
        else ""
    )
    st.markdown(
        f"""
        <div class="sas-page-header" {bg_style}>
            <div class="sas-page-header-main">
                {icon_badge}
                <div>
                    <div class="sas-page-title">{html.escape(title)}</div>
                    <div class="sas-page-subtitle">{html.escape(subtitle)}</div>
                </div>
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(
    title: str,
    subtitle: str = None,
    icon: str = "",
    accent: str = "blue",
) -> None:
    """Render a consistent section heading with a color-coded vector icon."""
    icon_html = (
        render_icon_badge(icon, accent=accent, size=16, box_size=30)
        if icon
        else ""
    )
    sub_html = (
        f'<div class="sas-section-sub">{html.escape(subtitle)}</div>'
        if subtitle
        else ""
    )
    st.markdown(
        f"""
        <div class="sas-section-header">
            <div class="sas-section-title-row">
                {icon_html}
                <div class="sas-section-title">{html.escape(title)}</div>
            </div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(
    label: str,
    value,
    icon: str = "bar_chart",
    delta: str = None,
    accent: str = "blue",
) -> None:
    """Render a single styled KPI metric card with color-coded vector icon."""
    allowed_accents = {"blue", "cyan", "success", "warning", "danger", "violet"}
    accent_class = f"accent-{accent}" if accent in allowed_accents else "accent-blue"
    icon_badge = render_icon_badge(icon, accent=accent, size=17, box_size=34)
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    delta_html = (
        f'<div class="sas-metric-delta">{html.escape(str(delta))}</div>'
        if delta
        else ""
    )

    st.markdown(
        f"""
        <div class="sas-metric-card {accent_class}">
            <div class="sas-metric-top">
                <div class="sas-metric-label">{safe_label}</div>
                {icon_badge}
            </div>
            <div class="sas-metric-value">{safe_value}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_row(metrics: list[dict]) -> None:
    """Render a responsive row of reusable KPI metric cards."""
    if not metrics:
        return

    columns = st.columns(len(metrics))
    for col, item in zip(columns, metrics):
        with col:
            render_metric_card(
                label=item["label"],
                value=item["value"],
                icon=item.get("icon", "bar_chart"),
                delta=item.get("delta"),
                accent=item.get("accent", "blue"),
            )


def render_camera_panel_header(
    title: str,
    subtitle: str,
    badge: str = "Camera Ready",
    icon: str = "camera",
    accent: str = "cyan",
) -> None:
    """Render a professional header bar above camera capture/stream areas."""
    icon_badge = render_icon_badge(icon, accent=accent, size=18, box_size=36)
    st.markdown(
        f"""
        <div class="sas-camera-panel">
            <div class="sas-camera-panel-left">
                {icon_badge}
                <div>
                    <div class="sas-camera-title">{html.escape(title)}</div>
                    <div class="sas-camera-meta">{html.escape(subtitle)}</div>
                </div>
            </div>
            <div class="sas-header-badge">{html.escape(badge)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
