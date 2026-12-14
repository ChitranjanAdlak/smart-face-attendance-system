"""InsightFace detection and embedding comparison engine."""

import json
from pathlib import Path

import insightface
import numpy as np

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


class FaceEngine:
    """Wrapper around InsightFace buffalo_l detector and embedder."""

    def __init__(self, det_size: int = None):
        resolved_size = det_size if det_size in (320, 640) else _load_det_size()
        self.det_size = (resolved_size, resolved_size)

        print(f"Loading face recognition model (det_size={self.det_size})...")
        self.app = insightface.app.FaceAnalysis(name="buffalo_l")
        self.app.prepare(ctx_id=0, det_size=self.det_size)
        print("Face recognition model loaded!")

    def get_faces(self, frame):
        """Detect faces in a camera frame."""
        return self.app.get(frame)

    def get_embedding(self, face):
        """Return the normalized embedding of a detected face."""
        return face.normed_embedding

    def compare_embeddings(self, saved_embeddings, live_embedding):
        """Return the highest cosine similarity."""
        similarities = np.dot(saved_embeddings, live_embedding)
        return float(np.max(similarities))
