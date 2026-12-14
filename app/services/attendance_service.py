"""Attendance persistence, Check-In/Check-Out, working hours, and punctuality services."""

import json
from datetime import datetime, time as dt_time, timedelta
from pathlib import Path

from app.database.connection import get_connection

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_SETTINGS_FILE = _PROJECT_ROOT / "app_settings.json"
_DEFAULT_SHIFT_START = "09:30"
_schema_verified = False


def _load_shift_settings() -> tuple[dt_time, int]:
    """Read shift start cutoff time and auto check-out cooldown from app_settings.json."""
    shift_str = _DEFAULT_SHIFT_START
    cooldown_mins = 5

    if _SETTINGS_FILE.exists():
        try:
            data = json.loads(_SETTINGS_FILE.read_text(encoding="utf-8"))
            shift_str = str(data.get("shift_start_time", _DEFAULT_SHIFT_START))
            cooldown_mins = int(data.get("checkout_cooldown_minutes", 5))
        except Exception:
            pass

    try:
        parts = [int(p) for p in shift_str.split(":")]
        cutoff = dt_time(parts[0], parts[1], parts[2] if len(parts) > 2 else 0)
    except Exception:
        cutoff = dt_time(9, 30, 0)

    return cutoff, max(cooldown_mins, 0)


def ensure_attendance_schema() -> None:
    """Idempotently ensure check_out_time and status columns exist on attendance table."""
    global _schema_verified
    if _schema_verified:
        return

    connection = get_connection()
    if connection is None:
        return

    cursor = connection.cursor()
    try:
        cursor.execute("SHOW COLUMNS FROM attendance")
        existing_cols = {row[0] for row in cursor.fetchall()}

        if "check_out_time" not in existing_cols:
            cursor.execute(
                "ALTER TABLE attendance ADD COLUMN check_out_time TIME NULL DEFAULT NULL AFTER attendance_time"
            )
        if "status" not in existing_cols:
            cursor.execute(
                "ALTER TABLE attendance ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'On Time' AFTER check_out_time"
            )

        connection.commit()
        _schema_verified = True
    except Exception as error:
        print("Attendance Schema Check Error:", error)
    finally:
        cursor.close()
        connection.close()


def _to_timedelta(val):
    """Normalize TIME column values (timedelta or datetime.time) to timedelta."""
    if val is None:
        return None
    if isinstance(val, timedelta):
        return val
    if isinstance(val, dt_time):
        return timedelta(hours=val.hour, minutes=val.minute, seconds=val.second)
    return None


def compute_working_hours(check_in_val, check_out_val) -> str:
    """Format duration between check-in and check-out as 'Xh Ym', or '—'."""
    t_in = _to_timedelta(check_in_val)
    t_out = _to_timedelta(check_out_val)
    if t_in is None or t_out is None:
        return "—"

    diff_seconds = int((t_out - t_in).total_seconds())
    if diff_seconds < 0:
        return "—"

    hours, remainder = divmod(diff_seconds, 3600)
    minutes = remainder // 60
    return f"{hours}h {minutes:02d}m"


def compute_working_minutes(check_in_val, check_out_val):
    """Return total worked minutes as float, or None if not checked out."""
    t_in = _to_timedelta(check_in_val)
    t_out = _to_timedelta(check_out_val)
    if t_in is None or t_out is None:
        return None
    diff_seconds = (t_out - t_in).total_seconds()
    return round(diff_seconds / 60.0, 1) if diff_seconds >= 0 else None


def _enrich_records(rows: list[dict]) -> list[dict]:
    """Attach computed working_hours and working_minutes to attendance rows."""
    for row in rows:
        check_in = row.get("attendance_time")
        check_out = row.get("check_out_time")
        row["working_hours"] = compute_working_hours(check_in, check_out)
        row["working_minutes"] = compute_working_minutes(check_in, check_out)
        if not row.get("status"):
            row["status"] = "On Time"
    return rows


def mark_attendance(employee_id) -> bool:
    """Record daily Check-In for employee_id with automatic On Time / Late status."""
    ensure_attendance_schema()
    connection = get_connection()
    if connection is None:
        return False

    cursor = connection.cursor()
    try:
        now = datetime.now()
        shift_cutoff, _ = _load_shift_settings()
        status = "Late" if now.time() > shift_cutoff else "On Time"

        query = """
            INSERT INTO attendance
            (employee_id, attendance_date, attendance_time, status)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (employee_id, now.date(), now.time().replace(microsecond=0), status))
        connection.commit()
        print(f"Attendance marked successfully! ({status})")
        return True

    except Exception as error:
        if getattr(error, "errno", None) == 1062:
            print("Attendance already marked today!")
        else:
            print("Attendance Error:", error)
        return False

    finally:
        cursor.close()
        connection.close()


def mark_check_out(employee_id, min_minutes: int = 0) -> tuple[bool, str]:
    """Record today's Check-Out time for an already checked-in employee."""
    ensure_attendance_schema()
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor(dictionary=True)
    try:
        now = datetime.now()
        today = now.date()
        cursor.execute(
            """
            SELECT attendance_id, attendance_time, check_out_time
            FROM attendance
            WHERE employee_id = %s AND attendance_date = %s
            """,
            (employee_id, today),
        )
        row = cursor.fetchone()

        if row is None:
            return False, "No check-in record found for today."

        if row["check_out_time"] is not None:
            return False, "Check-out is already recorded for today."

        t_in = _to_timedelta(row["attendance_time"])
        t_now = _to_timedelta(now.time().replace(microsecond=0))
        if t_in is not None and t_now is not None and min_minutes > 0:
            elapsed_seconds = (t_now - t_in).total_seconds()
            if elapsed_seconds < min_minutes * 60:
                remaining = max(1, int((min_minutes * 60 - elapsed_seconds + 59) // 60))
                return (
                    False,
                    f"Already checked in recently. Auto check-out unlocks in ~{remaining} min.",
                )

        cursor.execute(
            """
            UPDATE attendance
            SET check_out_time = %s
            WHERE attendance_id = %s
            """,
            (now.time().replace(microsecond=0), row["attendance_id"]),
        )
        connection.commit()
        return True, "Check-out recorded successfully!"

    except Exception as error:
        print("Check-Out Error:", error)
        return False, f"Check-out error: {error}"

    finally:
        cursor.close()
        connection.close()


def record_face_attendance(employee_id, mode: str = "auto") -> dict:
    """Unified Check-In / Check-Out handler for camera attendance workflows.

    mode: 'auto' (check-in first, then check-out after cooldown),
          'check_in' (only check-in),
          'check_out' (immediate check-out if checked in).
    """
    ensure_attendance_schema()
    connection = get_connection()
    if connection is None:
        return {"action": "error", "status": "Error", "message": "Database connection failed."}

    cursor = connection.cursor(dictionary=True)
    try:
        now = datetime.now()
        today = now.date()
        now_time = now.time().replace(microsecond=0)
        shift_cutoff, cooldown_mins = _load_shift_settings()

        cursor.execute(
            """
            SELECT attendance_id, attendance_time, check_out_time, status
            FROM attendance
            WHERE employee_id = %s AND attendance_date = %s
            """,
            (employee_id, today),
        )
        existing = cursor.fetchone()

        if existing is None:
            if mode == "check_out":
                return {
                    "action": "not_checked_in",
                    "status": "Pending Check-In",
                    "message": "No check-in recorded today yet. Switch to Check-In or Auto mode first.",
                }

            punctuality = "Late" if now_time > shift_cutoff else "On Time"
            cursor.execute(
                """
                INSERT INTO attendance (employee_id, attendance_date, attendance_time, status)
                VALUES (%s, %s, %s, %s)
                """,
                (employee_id, today, now_time, punctuality),
            )
            connection.commit()
            return {
                "action": "checked_in",
                "status": punctuality,
                "check_in": now_time.strftime("%H:%M:%S"),
                "working_hours": "—",
                "message": f"Check-in marked ({punctuality}) at {now_time.strftime('%H:%M:%S')}.",
            }

        # Existing check-in row found
        if mode == "check_in":
            return {
                "action": "already_checked_in",
                "status": existing.get("status") or "On Time",
                "message": "Already checked in today.",
            }

        if existing["check_out_time"] is not None:
            return {
                "action": "already_checked_out",
                "status": existing.get("status") or "On Time",
                "working_hours": compute_working_hours(
                    existing["attendance_time"], existing["check_out_time"]
                ),
                "message": "Both check-in and check-out are already completed for today.",
            }

        # Check-out eligible
        if mode == "auto" and cooldown_mins > 0:
            t_in = _to_timedelta(existing["attendance_time"])
            t_now = _to_timedelta(now_time)
            if t_in is not None and t_now is not None:
                elapsed_seconds = (t_now - t_in).total_seconds()
                if elapsed_seconds < cooldown_mins * 60:
                    remaining = max(1, int((cooldown_mins * 60 - elapsed_seconds + 59) // 60))
                    return {
                        "action": "already_checked_in",
                        "status": existing.get("status") or "On Time",
                        "message": f"Already checked in today (auto check-out ready in ~{remaining} min, or switch to Check-Out mode).",
                    }

        cursor.execute(
            "UPDATE attendance SET check_out_time = %s WHERE attendance_id = %s",
            (now_time, existing["attendance_id"]),
        )
        connection.commit()
        worked = compute_working_hours(existing["attendance_time"], now_time)
        return {
            "action": "checked_out",
            "status": existing.get("status") or "On Time",
            "check_out": now_time.strftime("%H:%M:%S"),
            "working_hours": worked,
            "message": f"Check-out marked at {now_time.strftime('%H:%M:%S')} (Worked: {worked}).",
        }

    except Exception as error:
        print("Attendance Record Error:", error)
        return {"action": "error", "status": "Error", "message": str(error)}

    finally:
        cursor.close()
        connection.close()


def get_all_attendance():
    """Fetch all attendance records ordered by newest date and check-in time."""
    ensure_attendance_schema()
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
            SELECT
                a.attendance_id,
                a.employee_id,
                e.employee_name,
                a.attendance_date,
                a.attendance_time,
                a.check_out_time,
                a.status
            FROM attendance a
            JOIN employees e
            ON a.employee_id = e.employee_id
            ORDER BY a.attendance_date DESC,
                     a.attendance_time DESC
        """
        cursor.execute(query)
        return _enrich_records(cursor.fetchall())

    except Exception as error:
        print("Attendance History Error:", error)
        return []

    finally:
        cursor.close()
        connection.close()


def get_employee_attendance(employee_id):
    """Fetch attendance records for a specific employee."""
    ensure_attendance_schema()
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
            SELECT
                a.attendance_id,
                a.employee_id,
                e.employee_name,
                a.attendance_date,
                a.attendance_time,
                a.check_out_time,
                a.status
            FROM attendance a
            JOIN employees e
            ON a.employee_id = e.employee_id
            WHERE a.employee_id = %s
            ORDER BY a.attendance_date DESC
        """
        cursor.execute(query, (employee_id,))
        return _enrich_records(cursor.fetchall())

    except Exception as error:
        print("Employee Attendance Error:", error)
        return []

    finally:
        cursor.close()
        connection.close()


def get_daily_attendance(attendance_date):
    """Fetch attendance records for a given date."""
    ensure_attendance_schema()
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)
    try:
        query = """
            SELECT
                a.attendance_id,
                e.employee_id,
                e.employee_name,
                a.attendance_date,
                a.attendance_time,
                a.check_out_time,
                a.status
            FROM attendance a
            JOIN employees e
            ON a.employee_id = e.employee_id
            WHERE a.attendance_date = %s
            ORDER BY a.attendance_time
        """
        cursor.execute(query, (attendance_date,))
        return _enrich_records(cursor.fetchall())

    except Exception as error:
        print("Daily Attendance Error:", error)
        return []

    finally:
        cursor.close()
        connection.close()


def get_total_present_days(employee_id):
    """Count distinct days an employee attended."""
    connection = get_connection()
    if connection is None:
        return 0

    cursor = connection.cursor()
    try:
        query = """
            SELECT COUNT(DISTINCT attendance_date)
            FROM attendance
            WHERE employee_id = %s
        """
        cursor.execute(query, (employee_id,))
        result = cursor.fetchone()
        return result[0]

    except Exception as error:
        print("Present Days Error:", error)
        return 0

    finally:
        cursor.close()
        connection.close()
