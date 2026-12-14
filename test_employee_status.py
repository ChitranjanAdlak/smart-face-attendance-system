
# ==========================================
# SECTION 1: Required Function Import
# Employee status aur details check karne ke liye functions import kar rahe hain.
# ==========================================

from app.services.face_recognition.employee.employee_service import (
    get_employee_by_id,
    update_employee_status
)


# ==========================================
# SECTION 2: Employee ID
# Jis employee ka status test karna hai uski ID yahan do.
# ==========================================

employee_id = 1


# ==========================================
# SECTION 3: Current Employee Details
# Database se employee ka current status check karenge.
# ==========================================

employee = get_employee_by_id(employee_id)

if employee:

    print("\n===== CURRENT EMPLOYEE DETAILS =====")
    print("Employee:", employee["employee_name"])
    print("Current Status:", "Active" if employee["is_active"] else "Inactive")

    # ==========================================
    # SECTION 4: Update Employee Status
    # Employee ko Inactive karne ki testing karenge.
    # ==========================================

    result = update_employee_status(employee_id, 1)

    if result:
        print("\nEmployee status updated successfully!")

    else:
        print("\nStatus update failed!")

    # ==========================================
    # SECTION 5: Verify Updated Status
    # Dobara database se status fetch karke verify karenge.
    # ==========================================

    updated_employee = get_employee_by_id(employee_id)

    print("\n===== UPDATED EMPLOYEE DETAILS =====")
    print("Employee:", updated_employee["employee_name"])
    print("Updated Status:", "Active" if updated_employee["is_active"] else "Inactive")

else:

    print("Employee not found!")
