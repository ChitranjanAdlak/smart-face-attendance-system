"""InsightFace detection and embedding comparison engine."""

import json
from pathlib import Path

import insightface
import numpy as np
import onnxruntime as ort

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_SETTINGS_FILE = _PROJECT_ROOT / "app_settings.json"
_DEFAULT_DET_SIZE = 320


def _load_det_size() -> int:
    """Read configured face detection resolution from app_settings.json."""
    if _SETTINGS_FILE.exists():
        try:
            data = json.loads(_SETTINGS_FILE.read_text(encoding="utf-8"))
            value = int(data.get("det_size", _DEFAULT_DET_SIZE))
            if value in (320, 640):
                return value
        except Exception:
            pass
    return _DEFAULT_DET_SIZE


def _select_providers() -> tuple[list[str], int]:
    """Choose available ONNX execution providers with safe CPU fallback."""
    try:
        available = ort.get_available_providers()
    except Exception:
        return ["CPUExecutionProvider"], -1

    if "CUDAExecutionProvider" in available:
        return ["CUDAExecutionProvider", "CPUExecutionProvider"], 0
    return ["CPUExecutionProvider"], -1


class FaceEngine:
    """Wrapper around InsightFace buffalo_l detector and embedder."""

    def __init__(self, det_size: int = None):
        resolved_size = det_size if det_size in (320, 640) else _load_det_size()
        self.det_size = (resolved_size, resolved_size)
        providers, ctx_id = _select_providers()
        self.active_provider = providers[0]

        print(f"Loading face recognition model (det_size={self.det_size}, providers={providers})...")
        try:
            self.app = insightface.app.FaceAnalysis(name="buffalo_l", providers=providers)
            self.app.prepare(ctx_id=ctx_id, det_size=self.det_size)
        except Exception:
            # Graceful fallback to CPU if GPU/DirectML initialization fails on host hardware.
            self.active_provider = "CPUExecutionProvider"
            self.app = insightface.app.FaceAnalysis(
                name="buffalo_l",
                providers=["CPUExecutionProvider"],
            )
            self.app.prepare(ctx_id=-1, det_size=self.det_size)
        print("Face recognition model loaded!")

    def get_faces(self, frame):
        """Detect faces in a camera frame safely."""
        if frame is None or getattr(frame, "size", 0) == 0:
            return []
        try:
            return self.app.get(frame)
        except Exception:
            return []

    def get_embedding(self, face):
        """Return the normalized embedding of a detected face."""
        return face.normed_embedding

    def compare_embeddings(self, saved_embeddings, live_embedding):
        """Return the highest cosine similarity."""
        similarities = np.dot(saved_embeddings, live_embedding)
        return float(np.max(similarities))
