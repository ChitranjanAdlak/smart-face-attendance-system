"""Automated unit tests for anti-spoofing and multi-frame liveness verification."""

import unittest
from types import SimpleNamespace

import numpy as np

from app.services.face_recognition.liveness import (
    MultiFrameLivenessTracker,
    assess_frame_liveness,
)


def _make_face(bbox, kps=None, pose=None):
    return SimpleNamespace(bbox=np.array(bbox, dtype=np.float32), kps=kps, pose=pose)


class TestLivenessDetection(unittest.TestCase):
    def test_rejects_small_face(self):
        frame = np.full((240, 320, 3), 120, dtype=np.uint8)
        face = _make_face([10, 10, 40, 40])
        is_live, _, reason = assess_frame_liveness(frame, face)
        self.assertFalse(is_live)
        self.assertIn("Move closer", reason)

    def test_rejects_flat_low_texture_face(self):
        frame = np.full((300, 300, 3), 128, dtype=np.uint8)
        face = _make_face([50, 50, 220, 220])
        is_live, _, _ = assess_frame_liveness(frame, face)
        self.assertFalse(is_live)

    def test_rejects_overexposed_glare_face(self):
        rng = np.random.default_rng(7)
        frame = np.full((300, 300, 3), 252, dtype=np.uint8)
        # Add edges so sharpness passes while glare stays excessive
        frame[80:160, 80:160] = rng.integers(0, 255, size=(80, 80, 3), dtype=np.uint8)
        frame[60:210, 60:210] = np.clip(frame[60:210, 60:210], 248, 255)
        face = _make_face([50, 50, 230, 230])
        is_live, _, _ = assess_frame_liveness(frame, face)
        self.assertFalse(is_live)

    def test_accepts_sharp_textured_face(self):
        rng = np.random.default_rng(123)
        frame = rng.integers(40, 210, size=(300, 300, 3), dtype=np.uint8)
        face = _make_face([50, 50, 220, 220])
        is_live, score, reason = assess_frame_liveness(frame, face)
        self.assertTrue(is_live, reason)
        self.assertGreaterEqual(score, 0.5)

    def test_multi_frame_tracker_detects_motion_and_resets_on_new_id(self):
        tracker = MultiFrameLivenessTracker(min_frames=3, min_motion_delta=0.005)
        base_kps = np.array([[90, 100], [150, 100], [120, 130], [95, 165], [145, 165]], dtype=np.float32)

        # Frame 1 & 2: still verifying
        ok1, _ = tracker.update(1, _make_face([50, 50, 200, 200], kps=base_kps))
        ok2, _ = tracker.update(1, _make_face([50, 50, 200, 200], kps=base_kps))
        self.assertFalse(ok1)
        self.assertFalse(ok2)

        # Frame 3 with subtle natural micro-movement -> confirmed
        moved_kps = base_kps + np.array([[3.0, 0.0], [3.0, 0.0], [3.0, 1.0], [3.0, 0.0], [3.0, 0.0]], dtype=np.float32)
        ok3, msg3 = tracker.update(1, _make_face([50, 50, 200, 200], kps=moved_kps))
        self.assertTrue(ok3, msg3)

        # Switching employee resets progress
        ok_new, _ = tracker.update(2, _make_face([50, 50, 200, 200], kps=base_kps))
        self.assertFalse(ok_new)


if __name__ == "__main__":
    unittest.main()
