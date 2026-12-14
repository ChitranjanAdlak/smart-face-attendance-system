from app.services.face_recognition.employee.employee_service import get_all_employees

employees = get_all_employees()

if not employees:
    print("No employees found!")

else:
    print("\nRegistered Employees")
    print("-" * 50)

    for emp in employees:
        print("ID:", emp["employee_id"])
        print("Name:", emp["employee_name"])
        print("Created:", emp["created_at"])
        print("Status:", "Active" if emp["is_active"] else "Inactive")
        print("-" * 50)