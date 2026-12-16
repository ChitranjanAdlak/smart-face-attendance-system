"""Main Dashboard page for Smart Attendance System."""

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.attendance_service import (
    get_all_attendance,
    get_daily_attendance,
)
from app.services.face_recognition.employee.employee_service import (
    get_all_employees,
)
from ui.components import (
    COLORS,
    format_time_value,
    init_page,
    render_hero_banner,
    render_interactive_3d_face_trigger,
    render_metric_row,
    render_section_header,
    style_plotly_chart,
)

HERO_IMAGE = init_page("Dashboard", page_icon="📊", bg_image="dashboard_hero.jpg")

hero_left, hero_right = st.columns([2.35, 1], vertical_alignment="center")
with hero_left:
    render_hero_banner(
        title="Smart Face Attendance System",
        subtitle="Real-time workforce facial recognition, automated attendance tracking, and daily analytics",
        image_path=HERO_IMAGE,
        kicker="Enterprise Biometric Suite",
        badge=f"Live • {date.today().strftime('%d %b %Y')}",
        icon="scan_face",
        accent="cyan",
        show_live_hud=False,
    )
with hero_right:
    render_interactive_3d_face_trigger(key_prefix="dashboard_top")

employees = get_all_employees()
today_attendance = get_daily_attendance(date.today())

total_employees = len(employees)
active_employees = sum(1 for emp in employees if emp["is_active"] == 1)
present_employee_ids = {record["employee_id"] for record in today_attendance}
present_today = len(present_employee_ids)
absent_today = max(active_employees - present_today, 0)
attendance_rate = (present_today / active_employees * 100) if active_employees > 0 else 0.0

render_metric_row([
    {
        "label": "Total Employees",
        "value": total_employees,
        "icon": "users",
        "delta": "Registered profiles",
        "accent": "blue",
    },
    {
        "label": "Active Employees",
        "value": active_employees,
        "icon": "user_check",
        "delta": "Eligible for check-in",
        "accent": "cyan",
    },
    {
        "label": "Present Today",
        "value": present_today,
        "icon": "check_circle",
        "delta": f"{attendance_rate:.0f}% attendance rate",
        "accent": "success",
    },
    {
        "label": "Absent Today",
        "value": absent_today,
        "icon": "alert_triangle",
        "delta": "Active not yet marked",
        "accent": "warning",
    },
])

attendance_records = get_all_attendance()
df = pd.DataFrame(attendance_records)

st.divider()
render_section_header(
    "Attendance Analytics",
    "Daily check-in trends, today's workforce split, and employee consistency",
    icon="bar_chart",
    accent="blue",
)

if not df.empty:
    df["attendance_date_dt"] = pd.to_datetime(df["attendance_date"])
    df["attendance_time_str"] = df["attendance_time"].apply(format_time_value)

    daily_data = (
        df.groupby("attendance_date_dt")
        .size()
        .reset_index(name="Total Present")
        .sort_values("attendance_date_dt")
    )
    daily_data["Date Label"] = daily_data["attendance_date_dt"].dt.strftime("%d %b")

    # Row 1: Daily Attendance Trend (Area Spline) + Today's Workforce Split (Donut)
    row1_col1, row1_col2 = st.columns([2, 1])

    with row1_col1:
        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Scatter(
                x=daily_data["Date Label"],
                y=daily_data["Total Present"],
                mode="lines+markers+text",
                name="Present",
                text=daily_data["Total Present"],
                textposition="top center",
                textfont={"color": COLORS["text_primary"], "size": 11},
                line={"color": COLORS["primary"], "width": 3, "shape": "spline"},
                fill="tozeroy",
                fillcolor="rgba(59, 130, 246, 0.18)",
                marker={
                    "size": 9,
                    "color": COLORS["accent"],
                    "line": {"width": 2, "color": COLORS["bg_main"]},
                },
                hovertemplate="<b>%{x}</b><br>Present: %{y} employees<extra></extra>",
            )
        )

        if active_employees > 0:
            fig_trend.add_hline(
                y=active_employees,
                line_dash="dot",
                line_color=COLORS["success"],
                annotation_text=f"Active Staff ({active_employees})",
                annotation_position="top right",
                annotation_font_color=COLORS["success"],
                annotation_font_size=11,
            )

        max_y = max(int(daily_data["Total Present"].max()), active_employees, 1)
        style_plotly_chart(fig_trend, title="Daily Attendance Trend", height=350)
        fig_trend.update_xaxes(title_text="Date", type="category")
        fig_trend.update_yaxes(
            title_text="Employees Present",
            range=[0, max_y + max(1, int(max_y * 0.25))],
            dtick=1 if max_y <= 12 else None,
        )
        fig_trend.update_layout(showlegend=False)
        st.plotly_chart(fig_trend, width="stretch")

    with row1_col2:
        if active_employees > 0:
            donut_labels = ["Present Today", "Absent Today"]
            donut_values = [present_today, absent_today]
            donut_colors = [COLORS["success"], COLORS["warning"]]
        else:
            donut_labels = ["No Active Staff"]
            donut_values = [1]
            donut_colors = [COLORS["border"]]

        fig_donut = go.Figure(
            data=[
                go.Pie(
                    labels=donut_labels,
                    values=donut_values,
                    hole=0.68,
                    marker={
                        "colors": donut_colors,
                        "line": {"color": COLORS["bg_card"], "width": 3},
                    },
                    textinfo="value",
                    textfont={"color": COLORS["text_primary"], "size": 13},
                    hovertemplate="<b>%{label}</b><br>Count: %{value} (%{percent})<extra></extra>",
                    sort=False,
                )
            ]
        )
        style_plotly_chart(fig_donut, title="Today's Workforce Status", height=350)
        fig_donut.update_layout(
            xaxis={"visible": False},
            yaxis={"visible": False},
            legend={
                "orientation": "h",
                "yanchor": "bottom",
                "y": -0.1,
                "xanchor": "center",
                "x": 0.5,
                "font": {"color": COLORS["text_secondary"], "size": 12},
            },
            annotations=[
                {
                    "text": (
                        f"<b>{attendance_rate:.0f}%</b><br>"
                        f"<span style='font-size:11px;color:{COLORS['text_secondary']}'>Present</span>"
                    ),
                    "x": 0.5,
                    "y": 0.5,
                    "font": {"size": 22, "color": COLORS["text_primary"]},
                    "showarrow": False,
                }
            ],
        )
        st.plotly_chart(fig_donut, width="stretch")

    # Row 2: Employee Attendance Leaderboard + Weekday Check-In Pattern
    row2_col1, row2_col2 = st.columns(2)

    with row2_col1:
        emp_summary = (
            df.groupby("employee_name")["attendance_date_dt"]
            .nunique()
            .reset_index(name="Days Present")
            .sort_values("Days Present", ascending=True)
            .tail(10)
        )
        max_emp_days = max(int(emp_summary["Days Present"].max()), 1)

        fig_emp = go.Figure(
            go.Bar(
                x=emp_summary["Days Present"],
                y=emp_summary["employee_name"],
                orientation="h",
                text=emp_summary["Days Present"].apply(lambda d: f"{d}d"),
                textposition="outside",
                textfont={"color": COLORS["text_primary"], "size": 11},
                marker={
                    "color": COLORS["accent"],
                    "cornerradius": 6,
                },
                hovertemplate="<b>%{y}</b><br>Total Days Present: %{x}<extra></extra>",
            )
        )
        style_plotly_chart(fig_emp, title="Top Consistent Employees", height=340)
        fig_emp.update_xaxes(
            title_text="Days Present",
            range=[0, max_emp_days + max(1, int(max_emp_days * 0.25))],
            dtick=1 if max_emp_days <= 12 else None,
        )
        fig_emp.update_yaxes(title_text="", showgrid=False)
        st.plotly_chart(fig_emp, width="stretch")

    with row2_col2:
        weekday_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        df["Weekday"] = df["attendance_date_dt"].dt.strftime("%a")
        weekday_counts = (
            df.groupby("Weekday")
            .size()
            .reindex(weekday_order, fill_value=0)
            .reset_index(name="Check-Ins")
        )
        weekday_counts.columns = ["Weekday", "Check-Ins"]
        max_wd = max(int(weekday_counts["Check-Ins"].max()), 1)

        bar_colors = [
            COLORS["primary"] if count > 0 else "rgba(38, 52, 73, 0.55)"
            for count in weekday_counts["Check-Ins"]
        ]

        fig_weekday = go.Figure(
            go.Bar(
                x=weekday_counts["Weekday"],
                y=weekday_counts["Check-Ins"],
                text=weekday_counts["Check-Ins"],
                textposition="outside",
                textfont={"color": COLORS["text_primary"], "size": 11},
                marker={
                    "color": bar_colors,
                    "cornerradius": 6,
                },
                hovertemplate="<b>%{x}</b><br>Total Check-Ins: %{y}<extra></extra>",
            )
        )
        style_plotly_chart(fig_weekday, title="Check-In Volume by Weekday", height=340)
        fig_weekday.update_xaxes(title_text="Day of Week", showgrid=False)
        fig_weekday.update_yaxes(
            title_text="Check-Ins",
            range=[0, max_wd + max(1, int(max_wd * 0.25))],
            dtick=1 if max_wd <= 12 else None,
        )
        st.plotly_chart(fig_weekday, width="stretch")

else:
    st.info("No attendance records available yet.")

st.divider()
render_section_header(
    "Recent Attendance",
    "Latest 10 employee check-in records",
    icon="clock",
    accent="cyan",
)

if not df.empty:
    recent_attendance = df.head(10).copy()
    recent_attendance["attendance_date"] = recent_attendance["attendance_date_dt"].dt.strftime(
        "%Y-%m-%d"
    )
    recent_attendance["check_out_str"] = recent_attendance["check_out_time"].apply(
        lambda val: format_time_value(val) if val is not None else "Active"
    )
    recent_attendance = recent_attendance[
        [
            "employee_name",
            "attendance_date",
            "attendance_time_str",
            "check_out_str",
            "working_hours",
            "status",
        ]
    ]
    recent_attendance.columns = [
        "Employee Name",
        "Date",
        "Check-In",
        "Check-Out",
        "Working Hours",
        "Status",
    ]
    st.dataframe(recent_attendance, width="stretch", hide_index=True)
else:
    st.info("No recent attendance available.")
