from app.services.attendance_service import get_employee_attendance

employee_id = 1

records = get_employee_attendance(employee_id)

if records:
    for record in records:
        print(record)
else:
    print("No attendance records found!")