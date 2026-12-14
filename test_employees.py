# Attendance function import
from app.services.attendance_service import get_all_attendance

# MySQL se attendance fetch
attendance = get_all_attendance()

# Output display
print("\n===== ALL ATTENDANCE =====")
print(attendance)