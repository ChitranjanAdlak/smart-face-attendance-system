"""System Settings & Diagnostics page for Smart Attendance System."""

import json
import platform
import sys
from datetime import time as dt_time
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import get_connection
from app.services.face_recognition.camera_utils import probe_available_cameras
from app.services.face_recognition.employee.employee_service import (
    get_all_employees,
)
from ui.components import (
    init_page,
    render_metric_row,
    render_page_header,
    render_section_header,
)

BG_IMAGE = init_page("Settings", page_icon="⚙️", bg_image="settings_bg.jpg")

SETTINGS_FILE = PROJECT_ROOT / "app_settings.json"
EMBEDDINGS_DIR = PROJECT_ROOT / "face_data" / "embeddings"

DEFAULT_SETTINGS = {
    "similarity_threshold": 0.60,
    "camera_index": 0,
    "auto_mark": True,
    "det_size": 320,
    "shift_start_time": "09:30",
    "checkout_cooldown_minutes": 5,
    "liveness_enabled": True,
}


def _parse_time_str(value: str) -> dt_time:
    try:
        parts = [int(p) for p in str(value).split(":")]
        return dt_time(parts[0], parts[1])
    except Exception:
        return dt_time(9, 30)


def load_settings():
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
            return {**DEFAULT_SETTINGS, **data}
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()


def save_settings(settings_dict):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings_dict, file, indent=2)


render_page_header(
    title="System Settings & Diagnostics",
    subtitle="Configure face recognition thresholds, camera defaults, and monitor system health",
    icon="settings",
    badge="Configuration",
    accent="cyan",
    image_path=BG_IMAGE,
)

current_settings = load_settings()

render_section_header(
    "Face Recognition Configuration",
    "Default parameters used by live recognition and camera workflows",
    icon="sliders",
    accent="blue",
)

with st.form("settings_form"):
    col1, col2 = st.columns(2)

    with col1:
        threshold = st.slider(
            "Default Similarity Threshold",
            min_value=0.30,
            max_value=0.95,
            value=float(current_settings["similarity_threshold"]),
            step=0.05,
            help="Higher values enforce stricter matching; lower values allow more lenient matches.",
        )

        auto_mark = st.checkbox(
            "Auto-Mark Attendance by Default",
            value=bool(current_settings["auto_mark"]),
        )

        liveness_enabled = st.checkbox(
            "Enable Anti-Spoofing Liveness Check",
            value=bool(current_settings.get("liveness_enabled", True)),
            help="Rejects blurry/glare photos and requires live multi-frame presence on webcam.",
        )

        shift_start_input = st.time_input(
            "Shift Start Time (Late Cutoff)",
            value=_parse_time_str(current_settings.get("shift_start_time", "09:30")),
            help="Check-ins after this time are automatically marked as Late.",
        )

    with col2:
        camera_index = st.number_input(
            "Default Camera Index",
            min_value=0,
            max_value=10,
            value=int(current_settings["camera_index"]),
            step=1,
        )

        det_size = st.selectbox(
            "Face Detection Resolution",
            options=[320, 640],
            index=0 if int(current_settings["det_size"]) == 320 else 1,
            help="320px is faster for close-range webcams; 640px improves detection at greater distances.",
        )

        cooldown_minutes = st.number_input(
            "Auto Check-Out Cooldown (minutes)",
            min_value=0,
            max_value=240,
            value=int(current_settings.get("checkout_cooldown_minutes", 5)),
            step=1,
            help="Minimum wait time after check-in before Auto mode marks check-out.",
        )

    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        submitted = st.form_submit_button(
            "💾 Save Settings",
            type="primary",
            width="stretch",
        )
    with btn_col2:
        reset_clicked = st.form_submit_button(
            "🔄 Reset Defaults",
            width="stretch",
        )

if submitted:
    save_settings({
        "similarity_threshold": round(float(threshold), 2),
        "camera_index": int(camera_index),
        "auto_mark": bool(auto_mark),
        "det_size": int(det_size),
        "shift_start_time": shift_start_input.strftime("%H:%M"),
        "checkout_cooldown_minutes": int(cooldown_minutes),
        "liveness_enabled": bool(liveness_enabled),
    })
    st.cache_resource.clear()
    st.success("Settings saved successfully! Recognition engine cache refreshed.")

if reset_clicked:
    save_settings(DEFAULT_SETTINGS)
    st.cache_resource.clear()
    st.info("Settings have been reset to default values.")
    st.rerun()

st.divider()
render_section_header(
    "Database Diagnostics",
    "Verify MySQL connectivity and inspect table record counts",
    icon="database",
    accent="cyan",
)

if st.button("🔌 Test Database Connection", type="primary"):
    connection = get_connection()
    if connection is None:
        st.error("MySQL connection failed. Please verify database credentials and service status.")
    else:
        cursor = connection.cursor()
        try:
            table_stats = []
            for table_name in ("employees", "face_embeddings", "attendance"):
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                table_stats.append({"Table Name": table_name, "Row Count": count})

            st.success("MySQL database connected successfully!")
            st.dataframe(pd.DataFrame(table_stats), width="stretch", hide_index=True)
        except Exception as error:
            st.error(f"Database query error: {error}")
        finally:
            cursor.close()
            connection.close()

st.divider()
render_section_header(
    "Camera Hardware Diagnostics",
    "Scan connected USB/built-in cameras without crashing when hardware is unplugged",
    icon="camera",
    accent="blue",
)

if st.button("🎥 Scan Connected Local Cameras", key="scan_local_cameras"):
    with st.spinner("Probing local camera hardware..."):
        detected_cameras = probe_available_cameras(max_probe=5)
    if detected_cameras:
        st.success(f"Detected {len(detected_cameras)} working local camera device(s).")
        st.dataframe(pd.DataFrame(detected_cameras), width="stretch", hide_index=True)
    else:
        st.info(
            "No local hardware webcam detected on this host. "
            "Browser / Phone camera mode will still work seamlessly."
        )

st.divider()
render_section_header(
    "Face Embeddings Storage Status",
    "Compare registered database profiles against local .npy embedding backups",
    icon="cpu",
    accent="violet",
)

employees = get_all_employees()
npy_files = list(EMBEDDINGS_DIR.glob("*.npy")) if EMBEDDINGS_DIR.exists() else []
npy_stems = {file.stem.lower() for file in npy_files}

render_metric_row([
    {
        "label": "Registered Employees (DB)",
        "value": len(employees),
        "icon": "users",
        "delta": "Stored in MySQL",
        "accent": "blue",
    },
    {
        "label": "Local .npy Files",
        "value": len(npy_files),
        "icon": "hard_drive",
        "delta": "face_data/embeddings",
        "accent": "cyan",
    },
    {
        "label": "Model Backbone",
        "value": "buffalo_l",
        "icon": "cpu",
        "delta": "InsightFace ONNX",
        "accent": "success",
    },
])

if employees:
    sync_rows = []
    for emp in employees:
        has_backup = emp["employee_name"].lower() in npy_stems
        sync_rows.append({
            "Employee ID": emp["employee_id"],
            "Employee Name": emp["employee_name"],
            "Account Status": "Active" if emp["is_active"] == 1 else "Inactive",
            "Local .npy Backup": "✅ Present" if has_backup else "⚠️ Missing",
        })
    st.dataframe(pd.DataFrame(sync_rows), width="stretch", hide_index=True)

st.divider()
render_section_header(
    "Environment Information",
    "Runtime versions and configuration paths",
    icon="info",
    accent="blue",
)

env_data = [
    {"Property": "Python Version", "Value": platform.python_version()},
    {"Property": "OS Platform", "Value": f"{platform.system()} {platform.release()}"},
    {"Property": "Streamlit Version", "Value": st.__version__},
    {"Property": "Application Brand", "Value": "Smart Attendance System"},
    {"Property": "Settings File", "Value": str(SETTINGS_FILE.name)},
]
st.dataframe(pd.DataFrame(env_data), width="stretch", hide_index=True)
