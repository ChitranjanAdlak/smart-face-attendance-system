"""Automated tests for Employee ID gate, hardware/camera resilience, and mobile/3D UI."""

import base64
import io
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
from PIL import Image

from app.services.face_recognition.camera_utils import (
    decode_data_url_safe,
    decode_image_bytes_safe,
    open_camera_with_fallback,
    prepare_frame_for_recognition,
    read_frame_safe,
    release_camera_safe,
)
from app.services.face_recognition.employee.employee_service import (
    resolve_employee_for_attendance,
)
from app.services.face_recognition.face_engine import _select_providers
from ui.components.cards import _build_live_scanner_hud
from ui.components.theme import _GLOBAL_CSS

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestEmployeeAttendanceGate(unittest.TestCase):
    def setUp(self):
        self.registered = {
            1: {"name": "Rahul Sharma", "embeddings": [np.ones(512, dtype=np.float32)]},
            2: {"name": "Priya Verma", "embeddings": [np.ones(512, dtype=np.float32)]},
            12: {"name": "Rahul Patel", "embeddings": [np.ones(512, dtype=np.float32)]},
        }
        self.all_employees = [
            {"employee_id": 1, "employee_name": "Rahul Sharma", "is_active": 1},
            {"employee_id": 2, "employee_name": "Priya Verma", "is_active": 1},
            {"employee_id": 12, "employee_name": "Rahul Patel", "is_active": 1},
            {"employee_id": 99, "employee_name": "Inactive User", "is_active": 0},
        ]

    def test_empty_identifier(self):
        res = resolve_employee_for_attendance("", self.registered, self.all_employees)
        self.assertEqual(res["status"], "empty")

    def test_numeric_and_emp_prefixed_ids(self):
        for raw in ("1", "001", "EMP001", "emp-1", "EMP_02"):
            expected_id = 2 if "2" in raw else 1
            res = resolve_employee_for_attendance(raw, self.registered, self.all_employees)
            self.assertEqual(res["status"], "found")
            self.assertEqual(res["employee_id"], expected_id)

    def test_exact_and_ambiguous_name_lookup(self):
        exact = resolve_employee_for_attendance("priya verma", self.registered, self.all_employees)
        self.assertEqual(exact["status"], "found")
        self.assertEqual(exact["employee_id"], 2)

        ambiguous = resolve_employee_for_attendance("rahul", self.registered, self.all_employees)
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertEqual(len(ambiguous["matches"]), 2)

    def test_unknown_employee_returns_please_add_employee(self):
        res = resolve_employee_for_attendance("EMP999", self.registered, self.all_employees)
        self.assertEqual(res["status"], "not_found")
        self.assertEqual(res["message"], "Please add employee")

    def test_inactive_employee_blocked(self):
        res = resolve_employee_for_attendance("99", self.registered, self.all_employees)
        self.assertEqual(res["status"], "inactive")


class TestHardwareAndMobileResilience(unittest.TestCase):
    def test_decode_image_bytes_handles_invalid_and_exif_rotation(self):
        self.assertIsNone(decode_image_bytes_safe(b""))
        self.assertIsNone(decode_image_bytes_safe(b"corrupt-bytes"))

        img = Image.new("RGB", (40, 20), color=(10, 120, 220))
        exif = img.getexif()
        exif[0x0112] = 6  # Rotate 90 CW (common mobile portrait EXIF orientation)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", exif=exif)

        bgr = decode_image_bytes_safe(buf.getvalue())
        self.assertIsNotNone(bgr)
        # After EXIF transpose, 40x20 becomes 20w x 40h -> shape (40, 20, 3)
        self.assertEqual(bgr.shape, (40, 20, 3))

    def test_decode_data_url_safe(self):
        self.assertIsNone(decode_data_url_safe(""))
        self.assertIsNone(decode_data_url_safe("data:image/jpeg;base64,!!!"))

        img = Image.new("RGB", (24, 24), color=(50, 100, 150))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        decoded = decode_data_url_safe(f"data:image/jpeg;base64,{b64}")
        self.assertIsNotNone(decoded)
        self.assertEqual(decoded.shape, (24, 24, 3))

    def test_camera_open_and_read_never_crash_when_hardware_missing_or_unplugged(self):
        broken_cap = MagicMock()
        broken_cap.isOpened.return_value = False
        with patch("app.services.face_recognition.camera_utils.cv2.VideoCapture", return_value=broken_cap):
            cap, idx, backend, err = open_camera_with_fallback(preferred_index=0, max_probe=2)
        self.assertIsNone(cap)
        self.assertIsNone(idx)
        self.assertTrue(len(err) > 0)

        unplugged_cap = MagicMock()
        unplugged_cap.isOpened.return_value = True
        unplugged_cap.read.side_effect = RuntimeError("USB camera disconnected")
        ok, frame = read_frame_safe(unplugged_cap, max_retries=2, retry_delay=0.0)
        self.assertFalse(ok)
        self.assertIsNone(frame)
        release_camera_safe(None)
        release_camera_safe(unplugged_cap)

    def test_face_engine_provider_fallback_to_cpu(self):
        with patch("app.services.face_recognition.face_engine.ort.get_available_providers", side_effect=RuntimeError("No GPU")):
            providers, ctx_id = _select_providers()
        self.assertEqual(providers, ["CPUExecutionProvider"])
        self.assertEqual(ctx_id, -1)

    def test_mobile_css_and_3d_hud_and_browser_cam_assets_exist(self):
        hud = _build_live_scanner_hud()
        self.assertIn("sas-face-3d-stage", hud)
        self.assertIn("sas-hud-orbit-3d", hud)
        self.assertIn("TOUCH TO SCAN", hud)

        self.assertIn("@media (max-width: 768px)", _GLOBAL_CSS)
        self.assertIn("@media (max-width: 640px)", _GLOBAL_CSS)

        cam_html = PROJECT_ROOT / "ui" / "components" / "live_browser_cam" / "index.html"
        face_3d_html = PROJECT_ROOT / "ui" / "components" / "face_3d_trigger" / "index.html"
        self.assertTrue(cam_html.exists())
        self.assertTrue(face_3d_html.exists())
        self.assertTrue((PROJECT_ROOT / "packages.txt").exists())

    def test_prepare_frame_resizes_oversized_and_handles_dark_and_dim_light(self):
        dark = np.full((120, 120, 3), 5, dtype=np.uint8)
        _, dark_info = prepare_frame_for_recognition(dark)
        self.assertEqual(dark_info["lighting_status"], "too_dark")

        rng = np.random.default_rng(42)
        dim = rng.integers(15, 55, size=(1200, 1600, 3), dtype=np.uint8)
        processed, dim_info = prepare_frame_for_recognition(dim, max_dim=960)
        self.assertEqual(max(processed.shape[:2]), 960)
        self.assertEqual(dim_info["lighting_status"], "dim")
        self.assertTrue(dim_info["enhanced"])


if __name__ == "__main__":
    unittest.main()
