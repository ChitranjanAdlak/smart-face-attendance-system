"""Browser & mobile live camera Streamlit component with ack-paced streaming and HTTP mobile fallback."""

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
    interval_ms: int = 850,
    last_processed_seq: int = -1,
    facing_mode: str = "user",
    status_text: str = "Align your face inside the scanner ring",
    key: str = "live_browser_cam",
) -> Optional[dict]:
    """
    Render a live browser/mobile camera stream with Python ack-gated frame pacing.

    Returns a dict with `image` (data URL) and `seq` when a new frame is captured,
    or None if no frame has been emitted yet.
    """
    return _live_browser_cam_func(
        active=active,
        paused=paused,
        intervalMs=int(interval_ms),
        lastProcessedSeq=int(last_processed_seq),
        facingMode=facing_mode,
        statusText=status_text,
        key=key,
        default=None,
    )
