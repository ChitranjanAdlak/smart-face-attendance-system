"""Admin authentication and Kiosk Mode access control helpers."""

import hmac
import os
import streamlit as st

from app.database.connection import _load_env_file
from ui.components.cards import (
    render_interactive_3d_face_trigger,
    render_page_header,
    render_section_header,
)


def get_admin_credentials() -> tuple[str, str]:
    """Read configured Admin username and password from environment / .env."""
    _load_env_file()
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "Admin@2026")
    return username, password


def is_admin_authenticated() -> bool:
    """Return True if the current session is authenticated as Admin."""
    return bool(st.session_state.get("is_admin_authenticated", False))


def logout_admin() -> None:
    """Sign out the current Admin session."""
    st.session_state.is_admin_authenticated = False
    st.session_state.pop("admin_username", None)


def verify_admin_login(username: str, password: str) -> bool:
    """Constant-time credential verification against configured Admin credentials."""
    expected_user, expected_pass = get_admin_credentials()
    user_ok = hmac.compare_digest(username.strip(), expected_user)
    pass_ok = hmac.compare_digest(password, expected_pass)
    return user_ok and pass_ok


def require_admin_access() -> bool:
    """Render Admin Login gate if not authenticated; returns True when authorized."""
    if is_admin_authenticated():
        return True

    top_left, top_right = st.columns([2.35, 1], vertical_alignment="center")
    with top_left:
        render_page_header(
            title="Admin Authentication Required",
            subtitle="Sign in to access Dashboard, Employee Management, Reports, and Settings",
            icon="scan_face",
            badge="Protected Workspace",
            accent="blue",
        )
    with top_right:
        render_interactive_3d_face_trigger(key_prefix="auth_top")

    col_left, col_center, col_right = st.columns([1, 1.6, 1])

    with col_center:
        render_section_header(
            "Admin Sign In",
            "Employees can still use Mark Attendance Kiosk from the sidebar without logging in",
            icon="sliders",
            accent="cyan",
        )

        with st.form("admin_login_form"):
            username = st.text_input("Admin Username", placeholder="Enter admin username")
            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter admin password",
            )
            submitted = st.form_submit_button(
                "🔐 Sign In as Admin",
                type="primary",
                width="stretch",
            )

        if submitted:
            if verify_admin_login(username, password):
                st.session_state.is_admin_authenticated = True
                st.session_state.admin_username = username.strip()
                st.success("Signed in successfully!")
                st.rerun()
            else:
                st.error("Invalid admin username or password.")

        st.info(
            "📷 **Kiosk Mode:** Open **Mark Attendance** in the left sidebar for password-free employee face check-in."
        )
        try:
            st.page_link(
                "pages/mark_attendance.py",
                label="📷 Open Mark Attendance Kiosk",
                width="stretch",
            )
        except Exception:
            pass

    return False
