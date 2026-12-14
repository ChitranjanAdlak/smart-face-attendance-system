"""Employee Management page with directory, profile editing, status toggle, and delete."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.face_recognition.employee.employee_service import (
    delete_employee,
    get_all_employees,
    search_employee,
    update_employee_profile,
    update_employee_status,
)
from ui.components import (
    init_page,
    render_metric_row,
    render_page_header,
    render_section_header,
)

BG_IMAGE = init_page("Employees", page_icon="👥", bg_image="dashboard_hero.jpg")

render_page_header(
    title="Employee Management",
    subtitle="Search directory, edit employee profiles, update status, or remove records",
    icon="users",
    badge="Directory",
    accent="violet",
    image_path=BG_IMAGE,
)

employees = get_all_employees()

total_employees = len(employees)
active_employees = sum(1 for emp in employees if emp["is_active"] == 1)
inactive_employees = total_employees - active_employees

render_metric_row([
    {
        "label": "Total Employees",
        "value": total_employees,
        "icon": "users",
        "delta": "All registered accounts",
        "accent": "blue",
    },
    {
        "label": "Active Employees",
        "value": active_employees,
        "icon": "user_check",
        "delta": "Enabled for recognition",
        "accent": "success",
    },
    {
        "label": "Inactive Employees",
        "value": inactive_employees,
        "icon": "user_pause",
        "delta": "Suspended / deactivated",
        "accent": "warning",
    },
])

st.divider()
render_section_header(
    "Search & Directory",
    "Case-insensitive search across employee name, department, or designation",
    icon="search",
    accent="cyan",
)

search_term = st.text_input(
    "Search Employee",
    placeholder="Search by name, department, or role (any case)...",
)

if search_term.strip():
    display_employees = search_employee(search_term)
else:
    display_employees = employees

if display_employees:
    df = pd.DataFrame(display_employees)
    df = df.rename(columns={
        "employee_id": "Employee ID",
        "employee_name": "Employee Name",
        "department": "Department",
        "designation": "Designation",
        "email": "Email",
        "created_at": "Joining Date",
        "is_active": "Status",
    })
    df["Status"] = df["Status"].apply(
        lambda x: "Active" if x == 1 else "Inactive"
    )
    st.dataframe(df, width="stretch", hide_index=True)
else:
    st.info("No employees found matching your search.")

st.divider()

if employees:
    employee_options = {
        f'{emp["employee_name"]} (ID: {emp["employee_id"]})': emp
        for emp in employees
    }

    tab_edit, tab_status, tab_delete = st.tabs([
        "✏️ Edit Employee Profile",
        "⚙️ Update Status",
        "🗑️ Delete Employee",
    ])

    with tab_edit:
        render_section_header(
            "Edit Employee Profile",
            "Update name, department, designation, or contact email",
            icon="edit",
            accent="cyan",
        )
        edit_label = st.selectbox(
            "Select Employee to Edit",
            list(employee_options.keys()),
            key="edit_emp_select",
        )
        edit_emp = employee_options[edit_label]

        with st.form("edit_employee_form"):
            e_col1, e_col2 = st.columns(2)
            with e_col1:
                new_name = st.text_input("Full Name", value=edit_emp["employee_name"])
                new_dept = st.text_input("Department", value=edit_emp.get("department", "General"))
            with e_col2:
                new_desig = st.text_input("Designation", value=edit_emp.get("designation", "Employee"))
                new_email = st.text_input("Email", value=edit_emp.get("email", ""))

            save_profile = st.form_submit_button(
                "💾 Save Profile Changes",
                type="primary",
                width="stretch",
            )

        if save_profile:
            ok, msg = update_employee_profile(
                edit_emp["employee_id"],
                new_name,
                new_dept,
                new_desig,
                new_email,
            )
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_status:
        render_section_header(
            "Update Employee Status",
            "Activate or deactivate an employee for face recognition attendance",
            icon="sliders",
            accent="violet",
        )
        col_sel1, col_sel2 = st.columns(2)
        with col_sel1:
            selected_name = st.selectbox(
                "Select Employee",
                list(employee_options.keys()),
                key="status_emp_select",
            )

        selected_employee = employee_options[selected_name]
        current_status = selected_employee["is_active"]

        with col_sel2:
            new_status = st.selectbox(
                "Select New Status",
                options=[1, 0],
                format_func=lambda x: "Active" if x == 1 else "Inactive",
                index=0 if current_status == 1 else 1,
            )

        if st.button("Update Employee Status", type="primary"):
            if new_status == current_status:
                st.info("Employee already has this status.")
            else:
                result = update_employee_status(
                    selected_employee["employee_id"],
                    new_status,
                )
                if result:
                    st.success("Employee status updated successfully!")
                    st.rerun()
                else:
                    st.error("Unable to update employee status.")

    with tab_delete:
        render_section_header(
            "Delete Employee Record",
            "Permanently remove an employee, their face embeddings, and attendance logs",
            icon="alert_triangle",
            accent="danger",
        )
        del_label = st.selectbox(
            "Select Employee to Delete",
            list(employee_options.keys()),
            key="delete_emp_select",
        )
        del_emp = employee_options[del_label]

        confirm_delete = st.checkbox(
            f"I confirm permanently deleting '{del_emp['employee_name']}' (ID: {del_emp['employee_id']}) and all associated records.",
            key="confirm_delete_employee",
        )

        if st.button(
            "🗑️ Delete Employee Permanently",
            type="secondary",
            disabled=not confirm_delete,
        ):
            ok, msg = delete_employee(del_emp["employee_id"])
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
else:
    st.info("No employees available.")
