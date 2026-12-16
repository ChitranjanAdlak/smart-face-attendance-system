"""Centralized UI theme, vector icons, and reusable components."""

from ui.components.icons import get_svg_icon, render_icon_badge
from ui.components.theme import (
    ASSETS_DIR,
    COLORS,
    apply_page_background,
    init_page,
    inject_global_css,
    style_plotly_chart,
)
from ui.components.cards import (
    format_time_value,
    render_camera_panel_header,
    render_hero_banner,
    render_interactive_3d_face_trigger,
    render_metric_card,
    render_metric_row,
    render_page_header,
    render_section_header,
    render_sidebar_branding,
)

__all__ = [
    "ASSETS_DIR",
    "COLORS",
    "apply_page_background",
    "format_time_value",
    "get_svg_icon",
    "init_page",
    "inject_global_css",
    "render_camera_panel_header",
    "render_hero_banner",
    "render_icon_badge",
    "render_interactive_3d_face_trigger",
    "render_metric_card",
    "render_metric_row",
    "render_page_header",
    "render_section_header",
    "render_sidebar_branding",
    "style_plotly_chart",
]
