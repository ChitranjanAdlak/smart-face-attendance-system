"""Browser & mobile live camera Streamlit component using HTML5 getUserMedia."""

from pathlib import Path
from typing import Optional

import streamlit.components.v1 as components

_COMPONENT_DIR = Path(__file__).resolve().parent
_live_browser_cam_func = components.declare_component(
    "live_browser_cam",
    path=str(_COMPONENT_DIR),
)


def render_live_browser_camera(
    active: bool = True,
    paused: bool = False,
    interval_ms: int = 1200,
    facing_mode: str = "user",
    status_text: str = "Align your face inside the scanner ring",
    key: str = "live_browser_cam",
) -> Optional[dict]:
    """
    Render a live browser/mobile camera stream that periodically emits frames.

    Returns a dict with `image` (data URL) and `seq` when a new frame is captured,
    or None if no frame has been emitted yet.
    """
    return _live_browser_cam_func(
        active=active,
        paused=paused,
        intervalMs=int(interval_ms),
        facingMode=facing_mode,
        statusText=status_text,
        key=key,
        default=None,
    )
