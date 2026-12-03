import sys
from pathlib import Path
from typing import Any, Dict

# The ai/ folder sits at the repo root, next to backend/
_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.append(str(_ROOT))

try:
    from ai.inference.analyser import analyze_image, compute_similarity
    AI_AVAILABLE = True
except Exception:  # missing libraries, blocked files, etc.
    AI_AVAILABLE = False


def _empty_result() -> Dict[str, Any]:
    return {
        "detections": [],
        "primary_category": None,
        "confidence": 0.0,
        "severity": 0,
        "affected_area": "",
        "image_similarity": 0.0,
        "removal_status": "",
    }


def analyze(image_path: str) -> Dict[str, Any]:
    """Run the AI on one image. Never raises: returns an empty result on any failure."""
    if not AI_AVAILABLE:
        return _empty_result()
    try:
        return analyze_image(image_path)
    except Exception:
        return _empty_result()


def similarity(path_a: str, path_b: str) -> float:
    """Image similarity 0.0 to 1.0. Returns 0.0 if the AI is not available."""
    if not AI_AVAILABLE:
        return 0.0
    try:
        return float(compute_similarity(path_a, path_b))
    except Exception:
        return 0.0

