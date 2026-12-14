"""Reusable UI card, hero banner, header, sidebar, and formatting components."""

import html
from pathlib import Path
import streamlit as st

from ui.components.icons import get_svg_icon, render_icon_badge
from ui.components.theme import encode_image_base64


def format_time_value(value) -> str:
    """Format SQL TIME / timedelta values into HH:MM:SS strings."""
    if value is None:
        return ""
    if hasattr(value, "seconds"):
        total_seconds = int(value.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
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
    """Return animated SVG + CSS live biometric scanner HUD markup."""
    return """
    <div class="sas-scanner-hud">
        <div class="sas-hud-header">
            <span class="sas-hud-live"><span class="sas-live-dot"></span>LIVE FACE AI</span>
            <span>60 FPS HUD</span>
        </div>
        <div class="sas-hud-viewport">
            <div class="sas-hud-ring"></div>
            <div class="sas-hud-scanline"></div>
            <svg width="96" height="96" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg" style="position:relative;z-index:2;">
                <path d="M18 30V20H28M72 20H82V30M82 70V80H72M28 80H18V70" stroke="#3B82F6" stroke-width="2.2" stroke-linecap="round"/>
                <path d="M50 24C37 24 29 35 29 49C29 64 38 76 50 76C62 76 71 64 71 49C71 35 63 24 50 24Z" stroke="#22D3EE" stroke-width="1.5" stroke-opacity="0.75"/>
                <path d="M36 45H44M56 45H64M50 47V57M42 64C45 67 55 67 58 64" stroke="#67E8F9" stroke-width="1.4" stroke-linecap="round"/>
                <circle class="sas-hud-node" cx="40" cy="45" r="2.4" fill="#10B981"/>
                <circle class="sas-hud-node" cx="60" cy="45" r="2.4" fill="#10B981"/>
                <circle class="sas-hud-node" cx="50" cy="57" r="2.4" fill="#22D3EE"/>
                <circle class="sas-hud-node" cx="42" cy="64" r="2.1" fill="#3B82F6"/>
                <circle class="sas-hud-node" cx="58" cy="64" r="2.1" fill="#3B82F6"/>
            </svg>
        </div>
        <div class="sas-hud-footer">
            <span>NEURAL VECTOR 512D</span>
            <span class="sas-hud-match">READY • 98.4%</span>
        </div>
    </div>
    """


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
