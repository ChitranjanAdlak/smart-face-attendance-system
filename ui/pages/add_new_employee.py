"""Add New Employee page with sequential 5-sample face capture."""

import sys
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.face_recognition.camera_utils import (
    decode_image_bytes_safe,
    prepare_frame_for_recognition,
)
from app.services.face_recognition.employee.employee_service import EmployeeService
from ui.components import (
    init_page,
    render_camera_panel_header,
    render_page_header,
    render_section_header,
)

BG_IMAGE = init_page("Add New Employee", page_icon="🪪", bg_image="biometric_scan_bg.jpg")

TOTAL_SAMPLES = 5
SAMPLE_HINTS = [
    "Look straight at the camera with neutral expression",
    "Slightly turn your face to the left",
    "Slightly turn your face to the right",
    "Look straight with slightly raised chin",
    "Final clear front-facing photo in good lighting",
]


@st.cache_resource(show_spinner="Loading face registration model...")
def get_employee_service():
    return EmployeeService()


def _safe_get_employee_service():
    try:
        return get_employee_service(), None
    except Exception as exc:
        return None, str(exc)


def _init_registration_state():
    defaults = {
        "employee_registration_name": "",
        "employee_registration_dept": "General",
        "employee_registration_desig": "Employee",
        "employee_registration_email": "",
        "reg_embeddings": [],
        "reg_previews": [],
        "reg_cam_attempt": 0,
        "reg_feedback": None,
        "reg_completed_info": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_registration_form():
    st.session_state.employee_registration_name = ""
    st.session_state.employee_registration_dept = "General"
    st.session_state.employee_registration_desig = "Employee"
    st.session_state.employee_registration_email = ""
    st.session_state.reg_embeddings = []
    st.session_state.reg_previews = []
    st.session_state.reg_cam_attempt += 1
    st.session_state.reg_feedback = None
    st.session_state.reg_completed_info = None


def undo_last_sample():
    if st.session_state.reg_embeddings:
        st.session_state.reg_embeddings.pop()
    if st.session_state.reg_previews:
        st.session_state.reg_previews.pop()
    st.session_state.reg_cam_attempt += 1
    st.session_state.reg_feedback = ("info", "Last sample removed. Capture it again.")
    st.session_state.reg_completed_info = None


_init_registration_state()

render_page_header(
    title="Add New Employee",
    subtitle="Enter employee details and capture 5 face samples one by one",
    icon="user_plus",
    badge="Step-by-Step Enrollment",
    accent="blue",
    image_path=BG_IMAGE,
)

render_section_header(
    "Employee Details",
    "Provide the employee's full name before or during photo capture",
    icon="users",
    accent="cyan",
)

col_name, col_dept, col_reset = st.columns([2, 1.5, 1])

with col_name:
    employee_name = st.text_input(
        "Employee Name",
        key="employee_registration_name",
        placeholder="Enter employee full name",
    )

with col_dept:
    employee_dept = st.text_input(
        "Department",
        key="employee_registration_dept",
        placeholder="e.g. Engineering, HR, Operations",
    )

with col_reset:
    st.write("")
    st.button(
        "🔄 Reset All",
        width="stretch",
        on_click=reset_registration_form,
    )

col_desig, col_email = st.columns(2)
with col_desig:
    employee_desig = st.text_input(
        "Designation",
        key="employee_registration_desig",
        placeholder="e.g. Software Engineer, Manager",
    )
with col_email:
    employee_email = st.text_input(
        "Email (Optional)",
        key="employee_registration_email",
        placeholder="employee@company.com",
    )

st.divider()

captured_count = len(st.session_state.reg_embeddings)

# Step status strip across all 5 samples
step_cols = st.columns(TOTAL_SAMPLES)
for step_idx, col in enumerate(step_cols, start=1):
    with col:
        if step_idx <= captured_count:
            status_class = "ready"
            status_label = "✅ Captured"
        elif step_idx == captured_count + 1:
            status_class = "active"
            status_label = "📷 Active"
        else:
            status_class = "pending"
            status_label = "○ Pending"

        st.markdown(
            f"""
            <div class="sas-slot-status {status_class}">
                <span>Sample {step_idx}</span>
                <span>{status_label}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.progress(
    int((captured_count / TOTAL_SAMPLES) * 100),
    text=f"Capture Progress: {captured_count} of {TOTAL_SAMPLES} face samples verified",
)

if st.session_state.reg_feedback:
    level, message = st.session_state.reg_feedback
    if level == "error":
        st.error(message)
    elif level == "success":
        st.success(message)
    else:
        st.info(message)

# Sequential single-camera capture flow
if captured_count < TOTAL_SAMPLES:
    current_step = captured_count + 1
    hint = SAMPLE_HINTS[current_step - 1]

    render_camera_panel_header(
        title=f"Capture Sample {current_step} of {TOTAL_SAMPLES}",
        subtitle=hint,
        badge=f"Step {current_step}/{TOTAL_SAMPLES}",
        icon="camera",
        accent="cyan",
    )

    cam_col_left, cam_col_center, cam_col_right = st.columns([1, 2, 1])
    with cam_col_center:
        cam_key = f"add_emp_cam_{current_step}_{st.session_state.reg_cam_attempt}"
        photo = st.camera_input(
            f"Capture Sample {current_step}",
            key=cam_key,
            label_visibility="collapsed",
        )

        if captured_count > 0:
            st.button(
                "↩ Undo Last Sample",
                width="stretch",
                on_click=undo_last_sample,
            )

    if photo is not None:
        raw_frame = decode_image_bytes_safe(photo.getvalue())
        frame, _ = prepare_frame_for_recognition(raw_frame, max_dim=960)

        if frame is None:
            st.session_state.reg_feedback = (
                "error",
                f"Sample {current_step}: Could not decode image. Please capture again.",
            )
            st.session_state.reg_cam_attempt += 1
            st.rerun()
        else:
            service, service_err = _safe_get_employee_service()
            if service is None:
                st.error(f"Face recognition hardware/model unavailable: {service_err}")
                st.stop()
            embedding = service.capture_employee_face(frame)

            if embedding is None:
                st.session_state.reg_feedback = (
                    "error",
                    f"Sample {current_step}: No face or multiple faces detected. Keep one clear face in view and retake.",
                )
                st.session_state.reg_cam_attempt += 1
                st.rerun()
            else:
                duplicate_match = service.find_matching_employee(embedding)
                if duplicate_match is not None:
                    st.session_state.reg_feedback = (
                        "error",
                        f"Duplicate face detected: this face matches existing employee "
                        f"'{duplicate_match['employee_name']}' (ID: {duplicate_match['employee_id']}).",
                    )
                    st.session_state.reg_cam_attempt += 1
                    st.rerun()

                ok, encoded = cv2.imencode(".jpg", frame)
                preview_bytes = encoded.tobytes() if ok else photo.getvalue()
                st.session_state.reg_embeddings.append(embedding)
                st.session_state.reg_previews.append(preview_bytes)
                st.session_state.reg_cam_attempt += 1
                if current_step < TOTAL_SAMPLES:
                    st.session_state.reg_feedback = (
                        "success",
                        f"Sample {current_step} of {TOTAL_SAMPLES} verified! Proceed to Sample {current_step + 1}.",
                    )
                else:
                    st.session_state.reg_feedback = (
                        "success",
                        "All 5 face samples verified! Click 'Save & Register Employee' below to finish.",
                    )
                st.rerun()

else:
    render_camera_panel_header(
        title="All 5 Face Samples Ready",
        subtitle="Review captured samples below and click Save & Register Employee.",
        badge="5 / 5 Verified",
        icon="check_circle",
        accent="success",
    )

    action_col1, action_col2 = st.columns([3, 1])
    with action_col1:
        save_clicked = st.button(
            "✅ Save & Register Employee",
            type="primary",
            width="stretch",
        )
    with action_col2:
        st.button(
            "↩ Redo Sample 5",
            width="stretch",
            on_click=undo_last_sample,
        )

    if save_clicked:
        cleaned_name = employee_name.strip()
        if not cleaned_name:
            st.error("Please enter the employee's full name before saving.")
        else:
            service, service_err = _safe_get_employee_service()
            if service is None:
                st.error(f"Face recognition hardware/model unavailable: {service_err}")
            else:
                try:
                    employee_id = service.save_employee_embeddings(
                        cleaned_name,
                        st.session_state.reg_embeddings,
                        department=employee_dept,
                        designation=employee_desig,
                        email=employee_email,
                    )
                    st.session_state.reg_completed_info = (cleaned_name, employee_id)
                    st.balloons()
                except ValueError as error:
                    st.error(str(error))
                except Exception as error:
                    st.error(f"Database Error: {error}")

    if st.session_state.reg_completed_info:
        saved_name, saved_id = st.session_state.reg_completed_info
        st.success(
            f"Employee '{saved_name}' registered successfully (Employee ID: {saved_id})."
        )
        st.button(
            "➕ Add Another Employee",
            type="primary",
            on_click=reset_registration_form,
        )

# Preview strip of already captured samples
if st.session_state.reg_previews:
    st.divider()
    render_section_header(
        "Captured Samples Preview",
        f"{len(st.session_state.reg_previews)} of {TOTAL_SAMPLES} verified photos",
        icon="camera",
        accent="success",
    )
    preview_cols = st.columns(TOTAL_SAMPLES)
    for idx, preview_bytes in enumerate(st.session_state.reg_previews, start=1):
        with preview_cols[idx - 1]:
            st.image(preview_bytes, caption=f"Sample {idx}", width="stretch")
