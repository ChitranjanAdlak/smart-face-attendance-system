"""Automated unit tests for attendance formatting, working hours, and admin auth."""

import unittest
from datetime import time as dt_time, timedelta

import pandas as pd

from app.services.attendance_service import (
    compute_working_hours,
    compute_working_minutes,
)
from ui.components.auth import verify_admin_login
from ui.components.cards import format_time_value


class TestAttendanceLogic(unittest.TestCase):
    def test_compute_working_hours_from_timedeltas(self):
        t_in = timedelta(hours=9, minutes=15)
        t_out = timedelta(hours=17, minutes=45)
        self.assertEqual(compute_working_hours(t_in, t_out), "8h 30m")
        self.assertEqual(compute_working_minutes(t_in, t_out), 510.0)

    def test_compute_working_hours_from_times(self):
        t_in = dt_time(9, 0, 0)
        t_out = dt_time(13, 5, 0)
        self.assertEqual(compute_working_hours(t_in, t_out), "4h 05m")

    def test_compute_working_hours_missing_or_invalid(self):
        self.assertEqual(compute_working_hours(timedelta(hours=9), None), "—")
        self.assertIsNone(compute_working_minutes(timedelta(hours=9), None))
        self.assertEqual(
            compute_working_hours(timedelta(hours=18), timedelta(hours=9)),
            "—",
        )

    def test_format_time_value(self):
        self.assertEqual(format_time_value(timedelta(hours=9, minutes=5, seconds=3)), "09:05:03")
        self.assertEqual(format_time_value(None), "")
        self.assertEqual(format_time_value(pd.NaT, default="Active"), "Active")
        self.assertEqual(format_time_value(float("nan"), default="—"), "—")

    def test_admin_login_verification(self):
        self.assertTrue(verify_admin_login("admin", "Admin@2026"))
        self.assertFalse(verify_admin_login("admin", "wrong_pass"))
        self.assertFalse(verify_admin_login("not_admin", "Admin@2026"))


if __name__ == "__main__":
    unittest.main()
