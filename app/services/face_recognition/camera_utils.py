"""Hardware-resilient camera probing, frame capture, and image decoding helpers."""

import base64
import io
import sys
import time
from typing import Optional

import cv2
import numpy as np
from PIL import Image, ImageOps


def _camera_backends() -> list[tuple[int, str]]:
    """Return ordered OpenCV capture backends appropriate for the current OS."""
    if sys.platform.startswith("win"):
        backends = []
        if hasattr(cv2, "CAP_DSHOW"):
            backends.append((cv2.CAP_DSHOW, "DirectShow"))
        if hasattr(cv2, "CAP_MSMF"):
            backends.append((cv2.CAP_MSMF, "MediaFoundation"))
        backends.append((cv2.CAP_ANY, "Auto"))
        return backends
    return [(cv2.CAP_ANY, "Auto")]


def _candidate_indices(preferred_index: int = 0, max_probe: int = 4) -> list[int]:
    """Build deduplicated camera index probe order starting with preferred_index."""
    ordered = []
    for idx in [preferred_index, *range(max_probe)]:
        try:
            idx_int = int(idx)
        except (TypeError, ValueError):
            continue
        if idx_int >= 0 and idx_int not in ordered:
            ordered.append(idx_int)
    return ordered or [0]


def release_camera_safe(camera) -> None:
    """Safely release an OpenCV VideoCapture object without raising."""
    if camera is None:
        return
    try:
        if camera.isOpened():
            camera.release()
    except Exception:
        pass


def open_camera_with_fallback(
    preferred_index: int = 0,
    max_probe: int = 4,
    warmup_frames: int = 4,
) -> tuple[Optional[cv2.VideoCapture], Optional[int], str, str]:
    """
    Attempt to open a working local camera across indices and OS backends.

    Returns:
        (capture, active_index, backend_name, error_message)
    """
    indices = _candidate_indices(preferred_index=preferred_index, max_probe=max_probe)
    backends = _camera_backends()
    last_error = "No working local camera hardware detected."

    for idx in indices:
        for backend_flag, backend_name in backends:
            cap = None
            try:
                cap = (
                    cv2.VideoCapture(idx)
                    if backend_flag == cv2.CAP_ANY
                    else cv2.VideoCapture(idx, backend_flag)
                )
                if cap is None or not cap.isOpened():
                    release_camera_safe(cap)
                    continue

                try:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    if hasattr(cv2, "CAP_PROP_BUFFERSIZE"):
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                except Exception:
                    pass

                frame_ok = False
                for _ in range(max(1, warmup_frames)):
                    ret, frame = cap.read()
                    if ret and frame is not None and getattr(frame, "size", 0) > 0:
                        frame_ok = True
                        break
                    time.sleep(0.04)

                if frame_ok:
                    return cap, idx, backend_name, ""

                last_error = f"Camera index {idx} ({backend_name}) opened but returned no frames."
                release_camera_safe(cap)
            except Exception as exc:
                last_error = f"Camera index {idx} ({backend_name}) error: {exc}"
                release_camera_safe(cap)

    return None, None, "", last_error


def read_frame_safe(
    camera,
    max_retries: int = 3,
    retry_delay: float = 0.05,
) -> tuple[bool, Optional[np.ndarray]]:
    """Read a video frame safely, tolerating transient USB/hardware hiccups."""
    if camera is None:
        return False, None

    for attempt in range(max(1, max_retries)):
        try:
            if not camera.isOpened():
                return False, None
            ret, frame = camera.read()
            if ret and frame is not None and getattr(frame, "size", 0) > 0:
                return True, frame
        except Exception:
            return False, None

        if attempt + 1 < max_retries:
            time.sleep(retry_delay)

    return False, None


def probe_available_cameras(max_probe: int = 4) -> list[dict]:
    """Detect available local camera indices without leaving any device locked."""
    found = []
    backends = _camera_backends()

    for idx in range(max_probe):
        for backend_flag, backend_name in backends:
            cap = None
            try:
                cap = (
                    cv2.VideoCapture(idx)
                    if backend_flag == cv2.CAP_ANY
                    else cv2.VideoCapture(idx, backend_flag)
                )
                if cap is not None and cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None and getattr(frame, "size", 0) > 0:
                        h, w = frame.shape[:2]
                        found.append({
                            "index": idx,
                            "backend": backend_name,
                            "resolution": f"{w}x{h}",
                        })
                        release_camera_safe(cap)
                        break
            except Exception:
                pass
            finally:
                release_camera_safe(cap)

    return found


def decode_image_bytes_safe(raw_bytes: bytes) -> Optional[np.ndarray]:
    """
    Decode captured image bytes into a BGR OpenCV array with EXIF orientation fix.

    Mobile browsers often embed EXIF rotation metadata in camera snapshots;
    normalizing orientation ensures face detection works reliably on phones.
    """
    if not raw_bytes:
        return None

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            oriented = ImageOps.exif_transpose(img).convert("RGB")
            rgb_array = np.asarray(oriented, dtype=np.uint8)
            return cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)
    except Exception:
        try:
            np_bytes = np.asarray(bytearray(raw_bytes), dtype=np.uint8)
            frame = cv2.imdecode(np_bytes, cv2.IMREAD_COLOR)
            return frame if frame is not None and getattr(frame, "size", 0) > 0 else None
        except Exception:
            return None


def decode_data_url_safe(data_url: str) -> Optional[np.ndarray]:
    """Decode a base64 image data URL from a browser camera into a BGR array."""
    if not data_url or not isinstance(data_url, str):
        return None
    try:
        encoded = data_url.split(",", 1)[1] if "," in data_url else data_url
        raw_bytes = base64.b64decode(encoded)
        return decode_image_bytes_safe(raw_bytes)
    except Exception:
        return None


def prepare_frame_for_recognition(
    frame_bgr: np.ndarray,
    max_dim: int = 960,
) -> tuple[Optional[np.ndarray], dict]:
    """
    Downscale oversized mobile snapshots for fast inference and brighten dim frames.

    Returns (processed_bgr, info_dict) where info_dict contains lighting_status
    ('too_dark', 'dim', 'good'), mean_luma, and enhanced (bool).
    """
    if frame_bgr is None or getattr(frame_bgr, "size", 0) == 0:
        return None, {"lighting_status": "invalid", "mean_luma": 0.0, "enhanced": False}

    h, w = frame_bgr.shape[:2]
    longest = max(h, w)
    working = frame_bgr
    if max_dim > 0 and longest > max_dim:
        scale = max_dim / float(longest)
        new_w = max(1, int(round(w * scale)))
        new_h = max(1, int(round(h * scale)))
        working = cv2.resize(frame_bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)

    lab = cv2.cvtColor(working, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    mean_luma = float(np.mean(l_channel))
    std_luma = float(np.std(l_channel))

    if mean_luma < 18.0 and std_luma < 10.0:
        return working, {
            "lighting_status": "too_dark",
            "mean_luma": round(mean_luma, 1),
            "enhanced": False,
        }

    if mean_luma < 92.0:
        clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
        l_enhanced = clahe.apply(l_channel)
        merged = cv2.merge((l_enhanced, a_channel, b_channel))
        enhanced_bgr = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
        # Gentle brightness lift for dim indoor lighting
        enhanced_bgr = cv2.convertScaleAbs(enhanced_bgr, alpha=1.12, beta=12)
        return enhanced_bgr, {
            "lighting_status": "dim",
            "mean_luma": round(mean_luma, 1),
            "enhanced": True,
        }

    return working, {
        "lighting_status": "good",
        "mean_luma": round(mean_luma, 1),
        "enhanced": False,
    }
