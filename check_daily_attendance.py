from app.services.attendance_service import get_daily_attendance
from datetime import date

today = date.today()

records = get_daily_attendance(today)

if records:
    for record in records:
        print(record)
else:
    print("No attendance found today!")