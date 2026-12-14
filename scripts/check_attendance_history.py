from app.services.attendance_service import get_all_attendance

records = get_all_attendance()

if records:
    for record in records:
        print(record)
else:
    print("No attendance records found!")