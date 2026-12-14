"""Mark Attendance page with Check-In, Check-Out, and punctuality status."""

import json
import sys
from datetime import date
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.attendance_service import (
    get_daily_attendance,
    record_face_attendance,
)
from app.services.face_recognition.employee.employee_service import (
    get_all_employees,
    get_registered_employees,
)
from app.services.face_recognition.face_engine import FaceEngine
from app.services.face_recognition.liveness import (
    MultiFrameLivenessTracker,
    assess_frame_liveness,
)
from ui.components import (
    format_time_value,
    init_page,
    render_camera_panel_header,
    render_metric_row,
    render_page_header,
    render_section_header,
)

BG_IMAGE = init_page(
    "Mark Attendance",
    page_icon="📷",
    bg_image="biometric_scan_bg.jpg",
    require_admin=False,
)

SETTINGS_FILE = PROJECT_ROOT / "app_settings.json"
DEFAULT_THRESHOLD = 0.60
DEFAULT_CAMERA_INDEX = 0
DEFAULT_AUTO_MARK = True
DEFAULT_LIVENESS_ENABLED = True


def load_recognition_defaults():
    """Load balanced defaults from app_settings.json without exposing manual controls."""
    threshold = DEFAULT_THRESHOLD
    camera_index = DEFAULT_CAMERA_INDEX
    auto_mark = DEFAULT_AUTO_MARK
    liveness_enabled = DEFAULT_LIVENESS_ENABLED

    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
            threshold = float(data.get("similarity_threshold", DEFAULT_THRESHOLD))
            camera_index = int(data.get("camera_index", DEFAULT_CAMERA_INDEX))
            auto_mark = bool(data.get("auto_mark", DEFAULT_AUTO_MARK))
            liveness_enabled = bool(data.get("liveness_enabled", DEFAULT_LIVENESS_ENABLED))
        except Exception:
            pass

    return threshold, camera_index, auto_mark, liveness_enabled


@st.cache_resource(show_spinner="Preparing face recognition engine...")
def get_face_engine():
    return FaceEngine()


def recognize_and_annotate(
    frame_bgr,
    face_engine,
    employees,
    threshold,
    auto_mark,
    attendance_mode,
    session_handled_ids,
    liveness_enabled: bool = True,
    liveness_tracker: MultiFrameLivenessTracker = None,
):
    """Detect faces, run anti-spoofing liveness check, match embeddings, and mark In/Out."""
    annotated = frame_bgr.copy()
    faces = face_engine.get_faces(annotated)
    results = []

    for face in faces:
        x1, y1, x2, y2 = map(int, face.bbox)

        if liveness_enabled:
            frame_live, live_score, live_reason = assess_frame_liveness(frame_bgr, face)
            if not frame_live:
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (11, 158, 245), 2)
                cv2.putText(
                    annotated,
                    "Liveness Check Failed",
                    (x1, max(y1 - 10, 25)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (11, 158, 245),
                    2,
                )
                results.append({
                    "Employee ID": "-",
                    "Employee Name": "Liveness Blocked",
                    "Confidence": f"{live_score * 100:.0f}%",
                    "Action": "liveness_failed",
                    "Status": "Spoof / Low Quality",
                    "Message": live_reason,
                })
                continue

        live_embedding = face_engine.get_embedding(face)

        best_match = None
        best_similarity = -1.0
        matched_id = None

        for employee_id, data in employees.items():
            saved_embeddings = np.asarray(data["embeddings"], dtype=np.float32)
            similarity = face_engine.compare_embeddings(
                saved_embeddings,
                live_embedding,
            )
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = data["name"]
                matched_id = employee_id

        if best_similarity >= threshold and matched_id is not None:
            if liveness_enabled and liveness_tracker is not None:
                multi_ok, multi_msg = liveness_tracker.update(matched_id, face)
                if not multi_ok:
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (212, 182, 6), 2)
                    cv2.putText(
                        annotated,
                        f"{best_match} (Verifying...)",
                        (x1, max(y1 - 10, 25)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65,
                        (212, 182, 6),
                        2,
                    )
                    results.append({
                        "Employee ID": matched_id,
                        "Employee Name": best_match,
                        "Confidence": f"{best_similarity * 100:.1f}%",
                        "Action": "verifying_liveness",
                        "Status": "Verifying Liveness",
                        "Message": multi_msg,
                    })
                    continue

            label = f"{best_match} ({best_similarity:.2f})"
            color = (16, 185, 129)
            action = "recognized"
            message = "Face recognized."
            punctuality = "—"

            if auto_mark:
                cache_key = (matched_id, attendance_mode)
                if cache_key in session_handled_ids:
                    cached = session_handled_ids[cache_key]
                    action = cached["action"]
                    punctuality = cached["status"]
                    message = cached["message"]
                else:
                    outcome = record_face_attendance(matched_id, mode=attendance_mode)
                    action = outcome["action"]
                    punctuality = outcome.get("status", "—")
                    message = outcome.get("message", "")
                    if action in ("checked_in", "checked_out", "already_checked_out"):
                        session_handled_ids[cache_key] = outcome

            results.append({
                "Employee ID": matched_id,
                "Employee Name": best_match,
                "Confidence": f"{best_similarity * 100:.1f}%",
                "Action": action,
                "Status": punctuality,
                "Message": message,
            })
        else:
            label = "Unknown"
            color = (68, 68, 239)
            results.append({
                "Employee ID": "-",
                "Employee Name": "Unknown",
                "Confidence": f"{max(best_similarity, 0.0) * 100:.1f}%",
                "Action": "not_matched",
                "Status": "Not Matched",
                "Message": "Face not recognized.",
            })

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            annotated,
            label,
            (x1, max(y1 - 10, 25)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2,
        )

    annotated_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
    return annotated_rgb, results


render_page_header(
    title="Mark Attendance",
    subtitle="Look at the camera to record your Check-In or Check-Out automatically",
    icon="scan_face",
    badge="Smart Check-In / Out",
    accent="cyan",
    image_path=BG_IMAGE,
)

threshold, camera_index, auto_mark, liveness_enabled = load_recognition_defaults()
employees = get_registered_employees()

if not employees:
    st.warning(
        "No active registered employees found. Please add an employee on the 'Add New Employee' page first."
    )
    st.stop()

all_active = [emp for emp in get_all_employees() if emp["is_active"] == 1]
today_records = get_daily_attendance(date.today())
marked_today_ids = {record["employee_id"] for record in today_records}
checked_out_count = sum(1 for rec in today_records if rec.get("check_out_time") is not None)
pending_count = max(len(all_active) - len(marked_today_ids), 0)

render_metric_row([
    {
        "label": "Checked In Today",
        "value": len(marked_today_ids),
        "icon": "check_circle",
        "delta": date.today().strftime("%d %b %Y"),
        "accent": "success",
    },
    {
        "label": "Checked Out Today",
        "value": checked_out_count,
        "icon": "clock",
        "delta": "Completed shifts",
        "accent": "cyan",
    },
    {
        "label": "Pending Check-In",
        "value": pending_count,
        "icon": "alert_triangle",
        "delta": "Active employees remaining",
        "accent": "warning",
    },
    {
        "label": "Registered Profiles",
        "value": len(employees),
        "icon": "users",
        "delta": "Ready for face check-in",
        "accent": "blue",
    },
])

st.divider()

mode_choice = st.radio(
    "Attendance Mode",
    options=[
        "🔄 Auto (Check-In / Check-Out)",
        "🟢 Check-In Only",
        "🔵 Check-Out Only",
    ],
    horizontal=True,
    help="Auto records Check-In on first scan and Check-Out on later return.",
)
mode_map = {
    "🔄 Auto (Check-In / Check-Out)": "auto",
    "🟢 Check-In Only": "check_in",
    "🔵 Check-Out Only": "check_out",
}
attendance_mode = mode_map[mode_choice]

tab_snapshot, tab_live = st.tabs([
    "📸 Quick Check-In / Out",
    "🎥 Live Attendance Camera",
])

with tab_snapshot:
    render_camera_panel_header(
        title="Quick Photo Check-In / Check-Out",
        subtitle="Position your face clearly in the frame and take a photo.",
        badge="1-Click Verification",
        icon="camera",
        accent="cyan",
    )

    col_cam, col_result = st.columns([3, 2])

    with col_cam:
        snapshot = st.camera_input(
            "Take a photo to mark attendance",
            key="mark_attendance_snapshot",
            label_visibility="collapsed",
        )

    with col_result:
        render_section_header(
            "Verification Status",
            "Check-In, Check-Out, and punctuality result appears here",
            icon="check_circle",
            accent="success",
        )

        if snapshot is None:
            st.info(
                "Ready to verify. Look directly at the camera and click 'Take Photo'."
            )
        else:
            image_bytes = np.asarray(bytearray(snapshot.getvalue()), dtype=np.uint8)
            frame_bgr = cv2.imdecode(image_bytes, cv2.IMREAD_COLOR)

            if frame_bgr is None:
                st.error("Unable to read the captured photo. Please try again.")
            else:
                face_engine = get_face_engine()
                session_handled = {}
                annotated_rgb, results = recognize_and_annotate(
                    frame_bgr,
                    face_engine,
                    employees,
                    threshold,
                    auto_mark,
                    attendance_mode,
                    session_handled,
                    liveness_enabled=liveness_enabled,
                )

                if not results:
                    st.warning(
                        "No face detected. Please face the camera in good lighting and try again."
                    )
                else:
                    for item in results:
                        act = item["Action"]
                        if act == "checked_in":
                            st.success(
                                f"✅ Welcome, **{item['Employee Name']}**! {item['Message']}"
                            )
                        elif act == "checked_out":
                            st.success(
                                f"🔵 Goodbye, **{item['Employee Name']}**! {item['Message']}"
                            )
                        elif act in ("already_checked_in", "already_checked_out"):
                            st.info(f"ℹ️ **{item['Employee Name']}**: {item['Message']}")
                        elif act == "not_checked_in":
                            st.warning(f"⚠️ **{item['Employee Name']}**: {item['Message']}")
                        elif act == "liveness_failed":
                            st.warning(f"🛡️ Liveness Check: {item['Message']}")
                        else:
                            st.error(
                                "❌ Face not recognized. Please align your face clearly or register first."
                            )

                    display_df = pd.DataFrame(results)[
                        ["Employee ID", "Employee Name", "Confidence", "Status"]
                    ]
                    st.dataframe(display_df, width="stretch", hide_index=True)
                    st.image(annotated_rgb, caption="Verified Frame", width="stretch")

with tab_live:
    render_camera_panel_header(
        title="Live Attendance Camera",
        subtitle="Hands-free continuous camera mode for automatic Check-In & Check-Out.",
        badge="Live Mode",
        icon="scan_face",
        accent="blue",
    )

    if "live_recognition_running" not in st.session_state:
        st.session_state.live_recognition_running = False

    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
    with btn_col1:
        if st.button("▶ Start Camera", type="primary", width="stretch"):
            st.session_state.live_recognition_running = True
    with btn_col2:
        if st.button("⏹ Stop Camera", width="stretch"):
            st.session_state.live_recognition_running = False

    frame_placeholder = st.empty()
    status_placeholder = st.empty()

    if st.session_state.live_recognition_running:
        face_engine = get_face_engine()
        camera = cv2.VideoCapture(camera_index)
        live_handled = {}
        liveness_tracker = MultiFrameLivenessTracker(min_frames=3)

        if not camera.isOpened():
            st.error(
                "Could not open the local webcam. Please check camera permissions or use Quick Check-In."
            )
            st.session_state.live_recognition_running = False
        else:
            try:
                while st.session_state.live_recognition_running:
                    ret, frame_bgr = camera.read()
                    if not ret:
                        status_placeholder.error("Unable to read video frame from camera.")
                        break

                    annotated_rgb, results = recognize_and_annotate(
                        frame_bgr,
                        face_engine,
                        employees,
                        threshold,
                        auto_mark,
                        attendance_mode,
                        live_handled,
                        liveness_enabled=liveness_enabled,
                        liveness_tracker=liveness_tracker,
                    )
                    frame_placeholder.image(annotated_rgb, width="stretch")

                    if results:
                        live_df = pd.DataFrame(results)[
                            ["Employee ID", "Employee Name", "Confidence", "Status", "Message"]
                        ]
                        status_placeholder.dataframe(live_df, width="stretch", hide_index=True)
                    else:
                        status_placeholder.info(
                            "Camera active — step in front of the camera to mark attendance."
                        )
            finally:
                camera.release()

st.divider()
render_section_header(
    "Today's Marked Attendance",
    "Check-In, Check-Out, Working Hours, and Punctuality status for today",
    icon="calendar",
    accent="cyan",
)

refreshed_today = get_daily_attendance(date.today())
if refreshed_today:
    df_today = pd.DataFrame(refreshed_today)
    df_today["attendance_time"] = df_today["attendance_time"].apply(format_time_value)
    df_today["check_out_str"] = df_today["check_out_time"].apply(
        lambda val: format_time_value(val) if val is not None else "Active"
    )
    df_today = df_today[
        [
            "employee_id",
            "employee_name",
            "attendance_time",
            "check_out_str",
            "working_hours",
            "status",
        ]
    ]
    df_today.columns = [
        "Employee ID",
        "Employee Name",
        "Check-In",
        "Check-Out",
        "Working Hours",
        "Status",
    ]
    st.dataframe(df_today, width="stretch", hide_index=True)
else:
    st.info("No attendance has been marked today yet.")
