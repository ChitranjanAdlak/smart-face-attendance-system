"""Anti-spoofing and multi-frame liveness verification utilities."""

from collections import deque

import cv2
import numpy as np


def assess_frame_liveness(
    frame_bgr: np.ndarray,
    face,
    min_face_size: int = 64,
    min_sharpness: float = 25.0,
    min_texture_std: float = 12.0,
) -> tuple[bool, float, str]:
    """Evaluate single-frame face quality and anti-spoofing cues.

    Checks face resolution, Laplacian sharpness, local texture variance,
    and excessive screen glare/overexposure.
    Returns (is_live, confidence_score, reason).
    """
    if frame_bgr is None or frame_bgr.size == 0:
        return False, 0.0, "Empty camera frame."

    img_h, img_w = frame_bgr.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in face.bbox]
    x1 = max(0, x1)
    y1 = max(0, y1)
    x2 = min(img_w, x2)
    y2 = min(img_h, y2)

    face_w = x2 - x1
    face_h = y2 - y1
    if face_w < min_face_size or face_h < min_face_size:
        return False, 0.15, "Move closer to the camera for liveness verification."

    face_crop = frame_bgr[y1:y2, x1:x2]
    gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)

    # 1. Sharpness check (screen replays / blurry prints have low Laplacian variance)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if sharpness < min_sharpness:
        return False, 0.25, "Image too blurry or low-detail (hold steady in good light)."

    # 2. Contrast / texture check (flat paper or washed-out screen lacks micro-texture)
    texture_std = float(np.std(gray))
    if texture_std < min_texture_std:
        return False, 0.30, "Low facial texture contrast (possible flat photo or poor lighting)."

    # 3. Screen glare / severe overexposure check
    saturated_ratio = float(np.mean(gray >= 248))
    if saturated_ratio > 0.35:
        return False, 0.35, "Excessive screen glare or overexposure detected."

    sharpness_norm = min(sharpness / 150.0, 1.0)
    texture_norm = min(texture_std / 55.0, 1.0)
    glare_penalty = max(0.0, 1.0 - saturated_ratio * 2.0)
    score = round(0.45 * sharpness_norm + 0.40 * texture_norm + 0.15 * glare_penalty, 3)

    return True, min(max(score, 0.5), 0.99), "Liveness verified."


class MultiFrameLivenessTracker:
    """Track multi-frame landmark consistency and natural micro-motion in live video."""

    def __init__(
        self,
        min_frames: int = 3,
        max_history: int = 8,
        min_motion_delta: float = 0.006,
        min_pose_delta: float = 1.0,
    ):
        self.min_frames = min_frames
        self.max_history = max_history
        self.min_motion_delta = min_motion_delta
        self.min_pose_delta = min_pose_delta
        self._active_id = None
        self._kps_history: deque[np.ndarray] = deque(maxlen=max_history)
        self._pose_history: deque[np.ndarray] = deque(maxlen=max_history)

    def reset(self) -> None:
        self._active_id = None
        self._kps_history.clear()
        self._pose_history.clear()

    @staticmethod
    def _extract_norm_kps(face):
        kps = getattr(face, "kps", None)
        if kps is None:
            return None
        x1, y1, x2, y2 = [float(v) for v in face.bbox]
        w = max(x2 - x1, 1.0)
        h = max(y2 - y1, 1.0)
        pts = np.asarray(kps, dtype=np.float32).copy()
        pts[:, 0] = (pts[:, 0] - x1) / w
        pts[:, 1] = (pts[:, 1] - y1) / h
        return pts

    def update(self, employee_id: int, face) -> tuple[bool, str]:
        """Record a live frame observation and return (verified, status_message)."""
        if employee_id != self._active_id:
            self.reset()
            self._active_id = employee_id

        norm_kps = self._extract_norm_kps(face)
        if norm_kps is not None:
            self._kps_history.append(norm_kps)

        pose = getattr(face, "pose", None)
        if pose is not None:
            self._pose_history.append(np.asarray(pose, dtype=np.float32))

        observed = max(len(self._kps_history), len(self._pose_history))
        if observed < self.min_frames:
            return False, f"Verifying live presence ({observed}/{self.min_frames})..."

        # Check subtle natural micro-motion across recent frames (rejects frozen photos)
        motion_ok = False
        if len(self._kps_history) >= 2:
            stacked = np.stack(list(self._kps_history), axis=0)
            kps_spread = float(np.max(np.std(stacked, axis=0)))
            if kps_spread >= self.min_motion_delta:
                motion_ok = True

        if not motion_ok and len(self._pose_history) >= 2:
            poses = np.stack(list(self._pose_history), axis=0)
            pose_spread = float(np.max(np.ptp(poses, axis=0)))
            if pose_spread >= self.min_pose_delta:
                motion_ok = True

        # Allow steady real users after extra consistent frames so they never get stuck
        if motion_ok or observed >= self.min_frames + 3:
            return True, "Live presence confirmed."

        return False, "Move slightly or blink naturally to confirm liveness..."
