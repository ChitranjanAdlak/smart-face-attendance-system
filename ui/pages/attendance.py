"""Attendance Management & Manual Check-In / Check-Out page."""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.attendance_service import (
    get_all_attendance,
    get_daily_attendance,
    get_employee_attendance,
    mark_attendance,
    mark_check_out,
)
from app.services.face_recognition.employee.employee_service import (
    get_all_employees,
)
from ui.components import (
    format_time_value,
    init_page,
    render_metric_row,
    render_page_header,
    render_section_header,
)

BG_IMAGE = init_page("Attendance", page_icon="📅", bg_image="attendance_bg.jpg")

render_page_header(
    title="Attendance Management",
    subtitle="Monitor daily Check-In / Check-Out, working hours, and record manual entries",
    icon="calendar",
    badge="Daily Log",
    accent="cyan",
    image_path=BG_IMAGE,
)

employees = get_all_employees()
active_employees = [emp for emp in employees if emp["is_active"] == 1]
today_records = get_daily_attendance(date.today())

present_today_map = {rec["employee_id"]: rec for rec in today_records}
total_active = len(active_employees)
present_count = len(present_today_map)
checked_out_count = sum(1 for rec in today_records if rec.get("check_out_time") is not None)
on_time_count = sum(1 for rec in today_records if (rec.get("status") or "On Time") == "On Time")
late_count = present_count - on_time_count
attendance_rate = (present_count / total_active * 100) if total_active > 0 else 0.0

render_metric_row([
    {
        "label": "Present Today",
        "value": present_count,
        "icon": "check_circle",
        "delta": f"{on_time_count} On Time • {late_count} Late",
        "accent": "success",
    },
    {
        "label": "Checked Out",
        "value": checked_out_count,
        "icon": "clock",
        "delta": f"{max(present_count - checked_out_count, 0)} still on shift",
        "accent": "cyan",
    },
    {
        "label": "Absent Today",
        "value": max(total_active - present_count, 0),
        "icon": "alert_triangle",
        "delta": "Pending check-in",
        "accent": "warning",
    },
    {
        "label": "Today's Rate",
        "value": f"{attendance_rate:.1f}%",
        "icon": "trending_up",
        "delta": f"Out of {total_active} active staff",
        "accent": "blue",
    },
])

st.divider()
render_section_header(
    "Attendance Log",
    "Filter attendance records by date, employee, or search query",
    icon="file_text",
    accent="blue",
)

filter_col1, filter_col2, filter_col3 = st.columns(3)

with filter_col1:
    view_mode = st.selectbox(
        "View Mode",
        ["Selected Date", "All Records", "By Employee"],
    )

with filter_col2:
    selected_date = st.date_input(
        "Select Date",
        value=date.today(),
        disabled=(view_mode != "Selected Date"),
    )

with filter_col3:
    employee_map = {
        f"{emp['employee_name']} (ID: {emp['employee_id']})": emp["employee_id"]
        for emp in employees
    }
    selected_emp_label = st.selectbox(
        "Select Employee",
        options=list(employee_map.keys()) if employee_map else ["No Employees"],
        disabled=(view_mode != "By Employee" or not employee_map),
    )

search_query = st.text_input(
    "Search by Employee Name",
    placeholder="Type employee name to filter...",
)

if view_mode == "Selected Date":
    records = get_daily_attendance(selected_date)
elif view_mode == "By Employee" and employee_map:
    records = get_employee_attendance(employee_map[selected_emp_label])
else:
    records = get_all_attendance()

if records:
    df = pd.DataFrame(records)
    df["attendance_time"] = df["attendance_time"].apply(format_time_value)
    df["check_out_str"] = df["check_out_time"].apply(
        lambda val: format_time_value(val) if val is not None else "—"
    )

    if search_query.strip():
        query_lower = search_query.strip().lower()
        df = df[
            df["employee_name"]
            .astype(str)
            .str.lower()
            .str.contains(query_lower, regex=False, na=False)
        ]

    if not df.empty:
        display_columns = [
            col
            for col in [
                "attendance_id",
                "employee_id",
                "employee_name",
                "attendance_date",
                "attendance_time",
                "check_out_str",
                "working_hours",
                "status",
            ]
            if col in df.columns
        ]
        df_display = df[display_columns].rename(columns={
            "attendance_id": "Attendance ID",
            "employee_id": "Employee ID",
            "employee_name": "Employee Name",
            "attendance_date": "Date",
            "attendance_time": "Check-In",
            "check_out_str": "Check-Out",
            "working_hours": "Working Hours",
            "status": "Status",
        })

        st.dataframe(df_display, width="stretch", hide_index=True)

        csv_data = df_display.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇ Download CSV",
            data=csv_data,
            file_name=f"attendance_{view_mode.lower().replace(' ', '_')}.csv",
            mime="text/csv",
        )
    else:
        st.info("No records matched the current filter.")
else:
    st.info("No attendance records available for the selected view.")

st.divider()

tab_status, tab_manual = st.tabs([
    "👥 Today's Present vs Absent",
    "✍️ Manual Check-In / Check-Out",
])

with tab_status:
    col_present, col_absent = st.columns(2)

    with col_present:
        render_section_header("Present Today", "Checked-in employees", icon="check_circle", accent="success")
        if today_records:
            df_present = pd.DataFrame(today_records)
            df_present["attendance_time"] = df_present["attendance_time"].apply(format_time_value)
            df_present["check_out_str"] = df_present["check_out_time"].apply(
                lambda val: format_time_value(val) if val is not None else "Active"
            )
            df_present = df_present[
                ["employee_id", "employee_name", "attendance_time", "check_out_str", "status"]
            ].rename(columns={
                "employee_id": "ID",
                "employee_name": "Name",
                "attendance_time": "Check-In",
                "check_out_str": "Check-Out",
                "status": "Status",
            })
            st.dataframe(df_present, width="stretch", hide_index=True)
        else:
            st.info("No employees marked present today yet.")

    with col_absent:
        render_section_header("Absent Today", "Active employees pending check-in", icon="alert_triangle", accent="warning")
        absent_employees = [
            {"ID": emp["employee_id"], "Name": emp["employee_name"]}
            for emp in active_employees
            if emp["employee_id"] not in present_today_map
        ]
        if absent_employees:
            st.dataframe(pd.DataFrame(absent_employees), width="stretch", hide_index=True)
        else:
            st.success("All active employees are present today!")

with tab_manual:
    render_section_header(
        "Manual Check-In / Check-Out",
        "Record today's Check-In or Check-Out manually for an active employee",
        icon="edit",
        accent="cyan",
    )
    if active_employees:
        def _status_label(emp_id: int) -> str:
            rec = present_today_map.get(emp_id)
            if rec is None:
                return "Absent"
            if rec.get("check_out_time") is not None:
                return "Checked Out"
            return f"Checked In ({rec.get('status', 'On Time')})"

        active_options = {
            f"{emp['employee_name']} (ID: {emp['employee_id']}) — {_status_label(emp['employee_id'])}": emp
            for emp in active_employees
        }

        chosen_label = st.selectbox(
            "Select Active Employee",
            list(active_options.keys()),
            key="manual_attendance_employee",
        )
        chosen_emp = active_options[chosen_label]
        chosen_id = chosen_emp["employee_id"]

        btn_in_col, btn_out_col = st.columns(2)
        with btn_in_col:
            if st.button("✅ Mark Check-In", type="primary", width="stretch"):
                if chosen_id in present_today_map:
                    st.info(f"{chosen_emp['employee_name']} is already checked in today.")
                else:
                    success = mark_attendance(chosen_id)
                    if success:
                        st.success(f"Check-In marked for {chosen_emp['employee_name']}!")
                        st.rerun()
                    else:
                        st.error("Unable to mark Check-In. Please verify database connection.")

        with btn_out_col:
            if st.button("🔵 Mark Check-Out", width="stretch"):
                ok, msg = mark_check_out(chosen_id, min_minutes=0)
                if ok:
                    st.success(f"{chosen_emp['employee_name']}: {msg}")
                    st.rerun()
                else:
                    st.warning(f"{chosen_emp['employee_name']}: {msg}")
    else:
        st.info("No active employees available for manual attendance.")
