"""Attendance Reports & Analytics page."""

import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.attendance_service import (
    get_all_attendance,
    get_employee_attendance,
    get_total_present_days,
)
from app.services.face_recognition.employee.employee_service import (
    get_all_employees,
)
from ui.components import (
    COLORS,
    format_time_value,
    init_page,
    render_metric_row,
    render_page_header,
    render_section_header,
    style_plotly_chart,
)

BG_IMAGE = init_page("Reports & Analytics", page_icon="📈", bg_image="reports_bg.jpg")

render_page_header(
    title="Attendance Reports & Analytics",
    subtitle="Analyze period trends, review employee attendance summaries, and export CSV reports",
    icon="trending_up",
    badge="Analytics",
    accent="violet",
    image_path=BG_IMAGE,
)

employees = get_all_employees()
attendance_records = get_all_attendance()

today = date.today()
default_start = today - timedelta(days=30)

render_section_header(
    "Report Filters",
    "Select date range and employee status scope",
    icon="sliders",
    accent="cyan",
)

filter_col1, filter_col2, filter_col3 = st.columns(3)

with filter_col1:
    start_date = st.date_input("Start Date", value=default_start)

with filter_col2:
    end_date = st.date_input("End Date", value=today)

with filter_col3:
    status_filter = st.selectbox(
        "Employee Status",
        ["All Employees", "Active Only", "Inactive Only"],
    )

if start_date > end_date:
    st.error("Start Date cannot be later than End Date.")
    st.stop()

if status_filter == "Active Only":
    filtered_employees = [emp for emp in employees if emp["is_active"] == 1]
elif status_filter == "Inactive Only":
    filtered_employees = [emp for emp in employees if emp["is_active"] == 0]
else:
    filtered_employees = employees

allowed_names = {emp["employee_name"] for emp in filtered_employees}

df_all = pd.DataFrame(attendance_records)

if not df_all.empty:
    df_all["attendance_date"] = pd.to_datetime(df_all["attendance_date"]).dt.date
    df_all["attendance_time_str"] = df_all["attendance_time"].apply(format_time_value)

    df_period = df_all[
        (df_all["attendance_date"] >= start_date)
        & (df_all["attendance_date"] <= end_date)
        & (df_all["employee_name"].isin(allowed_names))
    ].copy()
else:
    df_period = pd.DataFrame(
        columns=[
            "attendance_id",
            "employee_name",
            "attendance_date",
            "attendance_time",
            "attendance_time_str",
        ]
    )

total_logs = len(df_period)
unique_days = df_period["attendance_date"].nunique() if not df_period.empty else 0
avg_daily = (total_logs / unique_days) if unique_days > 0 else 0.0
unique_employees_present = df_period["employee_name"].nunique() if not df_period.empty else 0

st.write("")
render_metric_row([
    {
        "label": "Total Check-Ins",
        "value": total_logs,
        "icon": "trending_up",
        "delta": f"{start_date} to {end_date}",
        "accent": "blue",
    },
    {
        "label": "Active Attendance Days",
        "value": unique_days,
        "icon": "calendar",
        "delta": "Days with recorded logs",
        "accent": "cyan",
    },
    {
        "label": "Avg Present / Day",
        "value": f"{avg_daily:.1f}",
        "icon": "bar_chart",
        "delta": "Mean daily turnout",
        "accent": "success",
    },
    {
        "label": "Employees Attended",
        "value": f"{unique_employees_present}/{len(filtered_employees)}",
        "icon": "users",
        "delta": "In selected scope",
        "accent": "violet",
    },
])

st.divider()
render_section_header(
    "Period Analytics",
    "Daily check-in volume and employee-wise presence breakdown",
    icon="bar_chart",
    accent="blue",
)

if "reports_show_daily_chart" not in st.session_state:
    st.session_state.reports_show_daily_chart = False

if "reports_show_emp_chart" not in st.session_state:
    st.session_state.reports_show_emp_chart = False


def _toggle_daily_chart():
    st.session_state.reports_show_daily_chart = not st.session_state.reports_show_daily_chart


def _toggle_emp_chart():
    st.session_state.reports_show_emp_chart = not st.session_state.reports_show_emp_chart


if not df_period.empty:
    daily_counts = (
        df_period.groupby("attendance_date")
        .size()
        .reset_index(name="Present Count")
        .sort_values("attendance_date")
    )

    emp_counts = (
        df_period.groupby("employee_name")
        .size()
        .reset_index(name="Days Present")
        .sort_values("Days Present", ascending=False)
    )

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        daily_visible = st.session_state.reports_show_daily_chart
        st.button(
            "🙈 Hide Daily Attendance Graph" if daily_visible else "📊 Show Daily Attendance Graph",
            key="btn_toggle_daily_chart",
            type="secondary" if daily_visible else "primary",
            width="stretch",
            on_click=_toggle_daily_chart,
        )

        if daily_visible:
            fig_daily = px.bar(
                daily_counts,
                x="attendance_date",
                y="Present Count",
                color_discrete_sequence=[COLORS["primary"]],
            )
            fig_daily.update_xaxes(title_text="Date")
            fig_daily.update_yaxes(title_text="Present Count")
            style_plotly_chart(fig_daily, title="Daily Attendance Count")
            st.plotly_chart(fig_daily, width="stretch")
        else:
            st.info("Click 'Show Daily Attendance Graph' to view this chart.")

    with chart_col2:
        emp_visible = st.session_state.reports_show_emp_chart
        st.button(
            "🙈 Hide Employee-Wise Graph" if emp_visible else "📈 Show Employee-Wise Graph",
            key="btn_toggle_emp_chart",
            type="secondary" if emp_visible else "primary",
            width="stretch",
            on_click=_toggle_emp_chart,
        )

        if emp_visible:
            fig_emp = px.bar(
                emp_counts,
                x="employee_name",
                y="Days Present",
                color_discrete_sequence=[COLORS["accent"]],
            )
            fig_emp.update_xaxes(title_text="Employee")
            fig_emp.update_yaxes(title_text="Days Present")
            style_plotly_chart(fig_emp, title="Employee-Wise Present Days (Selected Period)")
            st.plotly_chart(fig_emp, width="stretch")
        else:
            st.info("Click 'Show Employee-Wise Graph' to view this chart.")
else:
    st.info("No attendance data found for the selected date range.")

st.divider()
render_section_header(
    "Employee-Wise Attendance Summary",
    "Period vs all-time attendance breakdown with CSV exports",
    icon="file_text",
    accent="violet",
)

summary_rows = []
for emp in filtered_employees:
    emp_name = emp["employee_name"]
    emp_id = emp["employee_id"]

    if not df_period.empty:
        emp_period_df = df_period[df_period["employee_name"] == emp_name]
        period_days = emp_period_df["attendance_date"].nunique()
        on_time_days = int((emp_period_df["status"] == "On Time").sum())
        late_days = int((emp_period_df["status"] == "Late").sum())
        worked_mins = emp_period_df["working_minutes"].dropna()
        if not worked_mins.empty:
            avg_m = int(round(worked_mins.mean()))
            avg_hours_str = f"{avg_m // 60}h {avg_m % 60:02d}m"
        else:
            avg_hours_str = "—"
        last_seen = emp_period_df["attendance_date"].max()
    else:
        period_days = 0
        on_time_days = 0
        late_days = 0
        avg_hours_str = "—"
        last_seen = None

    all_time_days = get_total_present_days(emp_id)

    summary_rows.append({
        "Employee ID": emp_id,
        "Employee Name": emp_name,
        "Status": "Active" if emp["is_active"] == 1 else "Inactive",
        "Present Days (Period)": period_days,
        "On-Time Days": on_time_days,
        "Late Days": late_days,
        "Avg Working Hours": avg_hours_str,
        "All-Time Present Days": all_time_days,
        "Last Attendance (Period)": str(last_seen) if last_seen else "N/A",
    })

if summary_rows:
    df_summary = pd.DataFrame(summary_rows)
    st.dataframe(df_summary, width="stretch", hide_index=True)

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="⬇ Download Summary Report (CSV)",
            data=df_summary.to_csv(index=False).encode("utf-8"),
            file_name=f"attendance_summary_{start_date}_to_{end_date}.csv",
            mime="text/csv",
            width="stretch",
        )

    with dl_col2:
        if not df_period.empty:
            export_df = df_period.copy()
            export_df["check_out_str"] = export_df["check_out_time"].apply(
                lambda val: format_time_value(val) if val is not None else "—"
            )
            export_logs = export_df[
                [
                    "attendance_id",
                    "employee_name",
                    "attendance_date",
                    "attendance_time_str",
                    "check_out_str",
                    "working_hours",
                    "status",
                ]
            ].rename(columns={
                "attendance_id": "Attendance ID",
                "employee_name": "Employee Name",
                "attendance_date": "Date",
                "attendance_time_str": "Check-In",
                "check_out_str": "Check-Out",
                "working_hours": "Working Hours",
                "status": "Status",
            })
            st.download_button(
                label="⬇ Download Detailed Logs (CSV)",
                data=export_logs.to_csv(index=False).encode("utf-8"),
                file_name=f"attendance_logs_{start_date}_to_{end_date}.csv",
                mime="text/csv",
                width="stretch",
            )
else:
    st.info("No employees matched the summary criteria.")

st.divider()
render_section_header(
    "Individual Employee Report",
    "Inspect complete check-in history for a specific employee",
    icon="user_check",
    accent="cyan",
)

if employees:
    emp_lookup = {
        f"{emp['employee_name']} (ID: {emp['employee_id']})": emp
        for emp in employees
    }
    selected_label = st.selectbox(
        "Select Employee for Detailed History",
        list(emp_lookup.keys()),
    )
    selected_emp = emp_lookup[selected_label]

    emp_history = get_employee_attendance(selected_emp["employee_id"])
    total_days = get_total_present_days(selected_emp["employee_id"])

    st.info(f"Total All-Time Present Days for {selected_emp['employee_name']}: **{total_days}**")

    if emp_history:
        df_emp_hist = pd.DataFrame(emp_history)
        df_emp_hist["attendance_time"] = df_emp_hist["attendance_time"].apply(format_time_value)
        df_emp_hist["check_out_str"] = df_emp_hist["check_out_time"].apply(
            lambda val: format_time_value(val) if val is not None else "—"
        )
        df_emp_hist = df_emp_hist[
            [
                "attendance_id",
                "employee_name",
                "attendance_date",
                "attendance_time",
                "check_out_str",
                "working_hours",
                "status",
            ]
        ].rename(columns={
            "attendance_id": "Attendance ID",
            "employee_name": "Employee Name",
            "attendance_date": "Date",
            "attendance_time": "Check-In",
            "check_out_str": "Check-Out",
            "working_hours": "Working Hours",
            "status": "Status",
        })
        st.dataframe(df_emp_hist, width="stretch", hide_index=True)
    else:
        st.info("No attendance records found for this employee.")
