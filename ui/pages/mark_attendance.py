"""Mark Attendance page with Employee ID gate, Check-In/Out, and live camera support."""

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
from app.services.face_recognition.camera_utils import (
    decode_data_url_safe,
    decode_image_bytes_safe,
    open_camera_with_fallback,
    prepare_frame_for_recognition,
    read_frame_safe,
    release_camera_safe,
)
from app.services.face_recognition.employee.employee_service import (
    get_all_employees,
    get_registered_employees,
    resolve_employee_for_attendance,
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
from ui.components.live_browser_cam import render_live_browser_camera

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
TERMINAL_ACTIONS = ("checked_in", "checked_out", "already_checked_in", "already_checked_out")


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


def _safe_get_face_engine():
    """Load FaceEngine safely so hardware or model errors never crash the page."""
    try:
        return get_face_engine(), None
    except Exception as exc:
        return None, str(exc)


def _reset_attendance_camera_state() -> None:
    """Clear active employee verification and camera session flags."""
    st.session_state.verified_attendance_employee = None
    st.session_state.attendance_lookup_feedback = None
    st.session_state.attendance_ambiguous_matches = []
    st.session_state.live_recognition_running = False
    st.session_state.live_browser_paused = False
    st.session_state.live_browser_last_seq = -1
    st.session_state.live_browser_last_result = None
    st.session_state.live_browser_last_frame = None
    st.session_state.live_browser_lighting = None


def _init_session_state() -> None:
    defaults = {
        "verified_attendance_employee": None,
        "attendance_lookup_feedback": None,
        "attendance_ambiguous_matches": [],
        "live_recognition_running": False,
        "live_browser_paused": False,
        "live_browser_last_seq": -1,
        "live_browser_last_result": None,
        "live_browser_last_frame": None,
        "live_browser_lighting": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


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
    expected_employee_name: str = None,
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
            label = "Mismatch" if expected_employee_name else "Unknown"
            color = (68, 68, 239)
            mismatch_msg = (
                f"Face does not match {expected_employee_name}."
                if expected_employee_name
                else "Face not recognized."
            )
            results.append({
                "Employee ID": "-",
                "Employee Name": label,
                "Confidence": f"{max(best_similarity, 0.0) * 100:.1f}%",
                "Action": "not_matched",
                "Status": "Not Matched",
                "Message": mismatch_msg,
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


def _render_verification_outcomes(results: list[dict], expected_name: str = None) -> None:
    """Display clear status alerts for recognized/rejected face verification results."""
    for item in results:
        act = item["Action"]
        if act == "checked_in":
            st.success(f"✅ Welcome, **{item['Employee Name']}**! {item['Message']}")
        elif act == "checked_out":
            st.success(f"🔵 Goodbye, **{item['Employee Name']}**! {item['Message']}")
        elif act in ("already_checked_in", "already_checked_out"):
            st.info(f"ℹ️ **{item['Employee Name']}**: {item['Message']}")
        elif act == "not_checked_in":
            st.warning(f"⚠️ **{item['Employee Name']}**: {item['Message']}")
        elif act == "liveness_failed":
            st.warning(f"🛡️ Liveness Check: {item['Message']}")
        elif act == "verifying_liveness":
            st.info(f"🔍 **{item['Employee Name']}**: {item['Message']}")
        else:
            if expected_name:
                st.error(
                    f"❌ Face does not match **{expected_name}**. Please position your face clearly."
                )
            else:
                st.error(
                    "❌ Face not recognized. Please align your face clearly or register first."
                )


_init_session_state()

render_page_header(
    title="Mark Attendance",
    subtitle="Enter your Employee ID or Name first, then verify your face to mark Check-In or Check-Out",
    icon="scan_face",
    badge="ID + Face Verification",
    accent="cyan",
    image_path=BG_IMAGE,
)

threshold, camera_index, auto_mark, liveness_enabled = load_recognition_defaults()
employees = get_registered_employees()
all_employees = get_all_employees()
all_active = [emp for emp in all_employees if emp["is_active"] == 1]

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

# Step 1: Mandatory Employee ID / Name Verification Gate
verified_emp = st.session_state.verified_attendance_employee

if verified_emp is None or verified_emp["employee_id"] not in employees:
    st.session_state.verified_attendance_employee = None
    render_section_header(
        "Step 1: Enter Employee ID or Name",
        "Camera opens only after your registered Employee ID or Name is verified",
        icon="user_check",
        accent="blue",
    )

    with st.form("verify_employee_id_form"):
        id_col, btn_col = st.columns([3, 1.4])
        with id_col:
            identifier_input = st.text_input(
                "Employee ID or Name",
                placeholder="e.g. 1, EMP001, or Rahul Sharma",
                help="Enter your numeric Employee ID (or EMP ID) or full registered name.",
            )
        with btn_col:
            st.write("")
            verify_clicked = st.form_submit_button(
                "🔓 Verify & Open Camera",
                type="primary",
                width="stretch",
            )

    if verify_clicked:
        lookup = resolve_employee_for_attendance(
            identifier_input,
            registered_employees=employees,
            all_employees=all_employees,
        )
        if lookup["status"] == "found":
            st.session_state.verified_attendance_employee = {
                "employee_id": lookup["employee_id"],
                "employee_name": lookup["employee_name"],
            }
            st.session_state.attendance_lookup_feedback = None
            st.session_state.attendance_ambiguous_matches = []
            st.session_state.live_browser_paused = False
            st.session_state.live_browser_last_seq = -1
            st.session_state.live_browser_last_result = None
            st.session_state.live_browser_last_frame = None
            st.rerun()
        elif lookup["status"] == "ambiguous":
            st.session_state.attendance_ambiguous_matches = lookup["matches"]
            st.session_state.attendance_lookup_feedback = ("warning", lookup["message"])
        elif lookup["status"] in ("not_found", "inactive"):
            st.session_state.attendance_ambiguous_matches = []
            st.session_state.attendance_lookup_feedback = ("error", lookup["message"])
        else:
            st.session_state.attendance_ambiguous_matches = []
            st.session_state.attendance_lookup_feedback = ("warning", lookup["message"])

    if st.session_state.attendance_lookup_feedback:
        level, fb_msg = st.session_state.attendance_lookup_feedback
        if level == "error":
            st.error(
                f"❌ **{fb_msg}** — Camera is locked until a valid registered Employee ID is entered."
            )
            try:
                st.page_link(
                    "pages/add_new_employee.py",
                    label="🪪 Go to Add New Employee (Admin)",
                )
            except Exception:
                pass
        else:
            st.warning(fb_msg)

    if st.session_state.attendance_ambiguous_matches:
        match_cols = st.columns(min(len(st.session_state.attendance_ambiguous_matches), 3))
        for idx, match in enumerate(st.session_state.attendance_ambiguous_matches):
            with match_cols[idx % len(match_cols)]:
                if st.button(
                    f"Select {match['employee_name']} (ID: {match['employee_id']})",
                    key=f"pick_emp_{match['employee_id']}",
                    width="stretch",
                ):
                    st.session_state.verified_attendance_employee = match
                    st.session_state.attendance_lookup_feedback = None
                    st.session_state.attendance_ambiguous_matches = []
                    st.rerun()

    st.info("🔒 Camera will open automatically right after Employee ID verification.")
else:
    verified_id = verified_emp["employee_id"]
    verified_name = verified_emp["employee_name"]
    target_employees = {verified_id: employees[verified_id]}

    header_col, switch_col = st.columns([3.5, 1.3])
    with header_col:
        st.success(
            f"✅ **ID Verified:** `{verified_name}` (Employee ID: `{verified_id}`) — Camera unlocked for face verification."
        )
    with switch_col:
        if st.button("🔄 Switch Employee ID", width="stretch"):
            _reset_attendance_camera_state()
            st.rerun()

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
        "📸 Quick Photo Check-In / Out",
        "🎥 Live Attendance Camera",
    ])

    with tab_snapshot:
        render_camera_panel_header(
            title=f"Quick Photo Verification — {verified_name}",
            subtitle="Position your face clearly in the frame and tap Take Photo.",
            badge=f"ID: {verified_id}",
            icon="camera",
            accent="cyan",
        )

        col_cam, col_result = st.columns([3, 2])

        with col_cam:
            snapshot = st.camera_input(
                "Take a photo to mark attendance",
                key=f"mark_attendance_snapshot_{verified_id}",
                label_visibility="collapsed",
            )
            mobile_upload = st.file_uploader(
                "📱 Phone Camera / Upload Fallback (if browser live camera is blocked on HTTP)",
                type=["jpg", "jpeg", "png"],
                key=f"mark_attendance_upload_{verified_id}",
                help="On mobile over local Wi-Fi HTTP, use this to open your phone camera or pick a photo.",
            )

        active_photo = snapshot if snapshot is not None else mobile_upload

        with col_result:
            render_section_header(
                "Verification Status",
                "Check-In, Check-Out, and punctuality result appears here",
                icon="check_circle",
                accent="success",
            )

            if active_photo is None:
                st.info(
                    f"Ready for **{verified_name}**. Look directly at the camera and tap 'Take Photo' (or use Phone Camera Fallback below)."
                )
            else:
                with st.status("🔍 Checking photo & verifying face...", expanded=True) as check_status:
                    st.write("📸 Photo received — optimizing size and lighting...")
                    raw_bgr = decode_image_bytes_safe(active_photo.getvalue())
                    frame_bgr, light_info = prepare_frame_for_recognition(raw_bgr, max_dim=960)

                    if frame_bgr is None:
                        check_status.update(label="❌ Could not read photo", state="error")
                        st.error("Unable to read the captured photo. Please take another photo.")
                    elif light_info.get("lighting_status") == "too_dark":
                        check_status.update(label="🌑 Too dark — please retake photo", state="error")
                        st.warning(
                            "🌑 **Photo click ho gayi hai, par bahut andhera hai.** Please thodi roshni mein fir se photo lein."
                        )
                        st.image(
                            cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB),
                            caption="Captured Photo (Too Dark — Please Retake)",
                            width="stretch",
                        )
                    else:
                        if light_info.get("enhanced"):
                            st.write("💡 Dim light detected — auto-enhanced clarity for recognition...")
                        st.write("🤖 Checking face against employee profile...")
                        face_engine, engine_err = _safe_get_face_engine()
                        if face_engine is None:
                            check_status.update(label="⚠️ Engine unavailable", state="error")
                            st.error(
                                f"Face recognition engine unavailable on this hardware: {engine_err}"
                            )
                        else:
                            session_handled = {}
                            annotated_rgb, results = recognize_and_annotate(
                                frame_bgr,
                                face_engine,
                                target_employees,
                                threshold,
                                auto_mark,
                                attendance_mode,
                                session_handled,
                                liveness_enabled=liveness_enabled,
                                expected_employee_name=verified_name,
                            )

                            if not results:
                                check_status.update(
                                    label="⚠️ Face not detected — please retake photo",
                                    state="error",
                                )
                                st.warning(
                                    "⚠️ **Photo capture ho gayi hai, par chehra clear samajh nahi aaya** (andhera, blur, ya angle ki wajah se). Please light mein seedha camera dekh kar **fir se photo lein**."
                                )
                                st.image(
                                    annotated_rgb,
                                    caption="Captured Photo (No Face Detected — Please Retake)",
                                    width="stretch",
                                )
                            else:
                                any_marked = any(item["Action"] in TERMINAL_ACTIONS for item in results)
                                check_status.update(
                                    label="✅ Check complete!" if any_marked else "⚠️ Verification finished",
                                    state="complete",
                                )
                                _render_verification_outcomes(results, expected_name=verified_name)
                                display_df = pd.DataFrame(results)[
                                    ["Employee ID", "Employee Name", "Confidence", "Status"]
                                ]
                                st.dataframe(display_df, width="stretch", hide_index=True)
                                st.image(annotated_rgb, caption="Verified Frame", width="stretch")

    with tab_live:
        render_camera_panel_header(
            title=f"Live Attendance Camera — {verified_name}",
            subtitle="Works on Phone & Desktop browsers, plus optional Local USB Webcam kiosk mode.",
            badge="Live Camera",
            icon="scan_face",
            accent="blue",
        )

        cam_source = st.radio(
            "Camera Source",
            options=[
                "🌐 Browser / Phone Live Camera (Recommended)",
                "🖥️ Local Hardware USB Webcam (Desktop Kiosk)",
            ],
            horizontal=True,
            key="live_camera_source_choice",
        )

        if cam_source.startswith("🌐"):
            ctrl1, ctrl2, _ = st.columns([1.3, 1.3, 2.4])
            with ctrl1:
                if st.button("🔁 Resume / Scan Again", width="stretch"):
                    st.session_state.live_browser_paused = False
                    st.session_state.live_browser_last_result = None
                    st.session_state.live_browser_last_frame = None
                    st.session_state.live_browser_lighting = None
                    st.rerun()
            with ctrl2:
                if st.button("🔄 Next Employee", width="stretch"):
                    _reset_attendance_camera_state()
                    st.rerun()

            col_live_cam, col_live_res = st.columns([3, 2])
            with col_live_cam:
                status_hint = (
                    f"Attendance processed for {verified_name}"
                    if st.session_state.live_browser_paused
                    else f"Scanning live for {verified_name} (ID: {verified_id})..."
                )
                cam_payload = render_live_browser_camera(
                    active=True,
                    paused=st.session_state.live_browser_paused,
                    interval_ms=850,
                    last_processed_seq=st.session_state.live_browser_last_seq,
                    facing_mode="user",
                    status_text=status_hint,
                    key=f"live_browser_cam_{verified_id}",
                )

            if (
                isinstance(cam_payload, dict)
                and cam_payload.get("image")
                and cam_payload.get("seq", -1) != st.session_state.live_browser_last_seq
                and not st.session_state.live_browser_paused
            ):
                new_seq = int(cam_payload.get("seq", -1))
                st.session_state.live_browser_last_seq = new_seq
                with st.spinner("🔍 Checking live frame..."):
                    raw_bgr = decode_data_url_safe(cam_payload["image"])
                    frame_bgr, light_info = prepare_frame_for_recognition(raw_bgr, max_dim=800)
                    st.session_state.live_browser_lighting = light_info.get("lighting_status")

                    if frame_bgr is None:
                        st.session_state.live_browser_last_result = []
                        st.session_state.live_browser_last_frame = None
                    elif light_info.get("lighting_status") == "too_dark":
                        st.session_state.live_browser_last_result = []
                        st.session_state.live_browser_last_frame = cv2.cvtColor(
                            frame_bgr, cv2.COLOR_BGR2RGB
                        )
                    else:
                        face_engine, engine_err = _safe_get_face_engine()
                        if face_engine is None:
                            st.session_state.live_browser_last_result = [
                                {
                                    "Employee ID": "-",
                                    "Employee Name": "Hardware Error",
                                    "Confidence": "0%",
                                    "Action": "error",
                                    "Status": "Engine Error",
                                    "Message": engine_err,
                                }
                            ]
                        else:
                            live_handled = {}
                            annotated_rgb, results = recognize_and_annotate(
                                frame_bgr,
                                face_engine,
                                target_employees,
                                threshold,
                                auto_mark,
                                attendance_mode,
                                live_handled,
                                liveness_enabled=liveness_enabled,
                                liveness_tracker=None,
                                expected_employee_name=verified_name,
                            )
                            st.session_state.live_browser_last_frame = annotated_rgb
                            st.session_state.live_browser_last_result = results
                            if any(item["Action"] in TERMINAL_ACTIONS for item in results):
                                st.session_state.live_browser_paused = True
                                st.rerun()

            with col_live_res:
                render_section_header(
                    "Live Scan Status",
                    "Automatic real-time verification feedback",
                    icon="check_circle",
                    accent="cyan",
                )
                last_results = st.session_state.live_browser_last_result
                if last_results is None:
                    st.info(
                        f"Live camera is ready for **{verified_name}**. Look at the ring or tap **Scan Now** (on mobile HTTP, tap **Open Phone Camera**)."
                    )
                elif st.session_state.live_browser_lighting == "too_dark":
                    st.warning(
                        "🌑 **Bahut andhera hai!** Chehra clear nahi dikh raha — please thodi light mein fir se scan karein."
                    )
                    if st.session_state.live_browser_last_frame is not None:
                        st.image(
                            st.session_state.live_browser_last_frame,
                            caption="Last Frame (Too Dark)",
                            width="stretch",
                        )
                elif not last_results:
                    st.warning(
                        "⚠️ **Frame check hua, par face clear nahi mila.** Thodi roshni mein seedha camera dekh kar fir se try karein."
                    )
                    if st.session_state.live_browser_last_frame is not None:
                        st.image(
                            st.session_state.live_browser_last_frame,
                            caption="Last Scanned Frame (Retake Needed)",
                            width="stretch",
                        )
                else:
                    _render_verification_outcomes(last_results, expected_name=verified_name)
                    live_df = pd.DataFrame(last_results)[
                        ["Employee ID", "Employee Name", "Confidence", "Status"]
                    ]
                    st.dataframe(live_df, width="stretch", hide_index=True)
                    if st.session_state.live_browser_last_frame is not None:
                        st.image(
                            st.session_state.live_browser_last_frame,
                            caption="Last Scanned Frame",
                            width="stretch",
                        )

        else:
            btn_col1, btn_col2, _ = st.columns([1.2, 1.2, 3])
            with btn_col1:
                if st.button("▶ Start USB Webcam", type="primary", width="stretch"):
                    st.session_state.live_recognition_running = True
            with btn_col2:
                if st.button("⏹ Stop USB Webcam", width="stretch"):
                    st.session_state.live_recognition_running = False

            frame_placeholder = st.empty()
            status_placeholder = st.empty()

            if st.session_state.live_recognition_running:
                face_engine, engine_err = _safe_get_face_engine()
                if face_engine is None:
                    st.error(f"Face recognition engine unavailable: {engine_err}")
                    st.session_state.live_recognition_running = False
                else:
                    camera, resolved_idx, backend_name, cam_err = open_camera_with_fallback(
                        preferred_index=camera_index
                    )
                    if camera is None:
                        st.error(
                            f"Local USB webcam could not open ({cam_err}). "
                            "Use 'Browser / Phone Live Camera' or 'Quick Photo' instead."
                        )
                        st.session_state.live_recognition_running = False
                    else:
                        status_placeholder.info(
                            f"Connected to local camera #{resolved_idx} ({backend_name}) for {verified_name}."
                        )
                        live_handled = {}
                        liveness_tracker = MultiFrameLivenessTracker(min_frames=3)
                        consecutive_failures = 0

                        try:
                            while st.session_state.live_recognition_running:
                                ret, frame_bgr = read_frame_safe(camera, max_retries=2)
                                if not ret:
                                    consecutive_failures += 1
                                    if consecutive_failures >= 5:
                                        status_placeholder.warning(
                                            "Camera feed interrupted (hardware unplugged or busy). Stopped safely."
                                        )
                                        st.session_state.live_recognition_running = False
                                        break
                                    continue

                                consecutive_failures = 0
                                prepared_bgr, _ = prepare_frame_for_recognition(
                                    frame_bgr, max_dim=800
                                )
                                annotated_rgb, results = recognize_and_annotate(
                                    prepared_bgr if prepared_bgr is not None else frame_bgr,
                                    face_engine,
                                    target_employees,
                                    threshold,
                                    auto_mark,
                                    attendance_mode,
                                    live_handled,
                                    liveness_enabled=liveness_enabled,
                                    liveness_tracker=liveness_tracker,
                                    expected_employee_name=verified_name,
                                )
                                frame_placeholder.image(annotated_rgb, width="stretch")

                                if results:
                                    live_df = pd.DataFrame(results)[
                                        ["Employee ID", "Employee Name", "Confidence", "Status", "Message"]
                                    ]
                                    status_placeholder.dataframe(
                                        live_df, width="stretch", hide_index=True
                                    )
                                    if any(item["Action"] in TERMINAL_ACTIONS for item in results):
                                        st.success(
                                            f"✅ Attendance completed for **{verified_name}**!"
                                        )
                                        st.session_state.live_recognition_running = False
                                        break
                                else:
                                    status_placeholder.info(
                                        f"Camera active — {verified_name}, step in front of the camera."
                                    )
                        except Exception as exc:
                            status_placeholder.error(
                                f"Camera hardware stopped safely after an error: {exc}"
                            )
                            st.session_state.live_recognition_running = False
                        finally:
                            release_camera_safe(camera)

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
        lambda val: format_time_value(val, default="Active")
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
