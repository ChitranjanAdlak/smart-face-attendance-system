"""Interactive clickable 3D Live Face HUD Streamlit component."""

from pathlib import Path
from typing import Optional

import streamlit.components.v1 as components

_COMPONENT_DIR = Path(__file__).resolve().parent
_face_3d_trigger_func = components.declare_component(
    "face_3d_trigger",
    path=str(_COMPONENT_DIR),
)


def render_face_3d_trigger(key: str = "face_3d_trigger") -> Optional[dict]:
    """Render the clickable 3D Live Face HUD and return click payload when tapped."""
    return _face_3d_trigger_func(key=key, default=None)
