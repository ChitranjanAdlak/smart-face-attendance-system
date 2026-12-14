from app.services.attendance_service import get_total_present_days

employee_id = 1

total_days = get_total_present_days(employee_id)

print("Employee ID:", employee_id)
print("Total Present Days:", total_days)