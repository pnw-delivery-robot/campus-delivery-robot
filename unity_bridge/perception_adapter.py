"""Optional: let the team's detector stop the demo model, when the `perception` package is importable.

    python -m unity_bridge.run_vision --model unity_bridge.perception_adapter:drive

Nothing from the team's perception repo is copied here. That repo (github.com/pnw-delivery-robot/perception,
looked at on 10 Dec 2026, commit 6e57360) has no Python package yet, only a README with a suggested layout and
RF-DETR as the detector. So the interface below is ASSUMED, and this module fails with a clear message when the
package is missing or does not have it:

    perception.detect(rgb) -> detections
        rgb          (height, width, 3) uint8, RGB
        detections   either a list of dicts {"label": str, "score": float, "box": (x0, y0, x1, y1) in pixels}
                     ("class_name" / "confidence" / "xyxy" are accepted too), or one object with arrays
                     .xyxy (n, 4), .confidence (n,), .class_id (n,) and optionally .data["class_name"], which is
                     the shape of supervision.Detections, what RF-DETR's predict() returns.

When the real package exists, change _normalise (and this docstring) to its real interface.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from .demo_models import walkway_follower

STOP_LABELS = ("person", "bicycle", "dog", "bench", "chair")
STOP_AREA = 0.08  # share of the picture a box must cover to stop the cart (chosen, not measured)
MIN_SCORE = 0.5


@dataclass(frozen=True)
class Detection:
    label: str
    score: float
    box: Tuple[float, float, float, float]  # x0, y0, x1, y1 in pixels


_detect: Optional[Callable[[np.ndarray], Any]] = None


def load_detector(module_name: str = "perception") -> Callable[[np.ndarray], Any]:
    """perception.detect, or ImportError / AttributeError saying what is missing."""
    try:
        module = importlib.import_module(module_name)
    except ImportError as e:
        raise ImportError(
            f"the {module_name!r} package is not importable ({e}). It is the team's repo "
            "github.com/pnw-delivery-robot/perception; install it into this environment, or use "
            "--model unity_bridge.demo_models:walkway_follower instead."
        ) from e
    detect = getattr(module, "detect", None)
    if not callable(detect):
        raise AttributeError(
            f"{module_name!r} has no detect(rgb) function; unity_bridge/perception_adapter.py assumes one "
            "(see its docstring) and must be changed to the package's real interface."
        )
    return detect


def _normalise(raw: Any) -> List[Detection]:
    if raw is None:
        return []
    if hasattr(raw, "xyxy"):  # supervision.Detections-like
        boxes = np.asarray(raw.xyxy, dtype=float).reshape(-1, 4)
        confidence = getattr(raw, "confidence", None)
        scores = np.ones(len(boxes)) if confidence is None else np.asarray(confidence, dtype=float).reshape(-1)
        names: Sequence[Any]
        data = getattr(raw, "data", None) or {}
        if "class_name" in data:
            names = list(data["class_name"])
        else:
            ids = getattr(raw, "class_id", None)
            names = [str(i) for i in (ids if ids is not None else [""] * len(boxes))]
        return [Detection(str(n), float(s), tuple(float(v) for v in b)) for n, s, b in zip(names, scores, boxes)]
    out = []
    for d in raw:
        label = d.get("label", d.get("class_name", ""))
        score = d.get("score", d.get("confidence", 1.0))
        box = d.get("box", d.get("xyxy"))
        out.append(Detection(str(label), float(score), tuple(float(v) for v in box)))
    return out


def should_stop(detections: Iterable[Detection], width: int, height: int) -> bool:
    """True when a confident stop-class box is big and overlaps the middle third of the picture."""
    for d in detections:
        if d.label not in STOP_LABELS or d.score < MIN_SCORE:
            continue
        x0, y0, x1, y1 = d.box
        area = max(0.0, x1 - x0) * max(0.0, y1 - y0) / float(width * height)
        overlaps_middle = x1 > width / 3.0 and x0 < 2.0 * width / 3.0
        if area >= STOP_AREA and overlaps_middle:
            return True
    return False


def drive(rgb: np.ndarray) -> Dict[str, Any]:
    """walkway_follower, but forward is 0 while the detector sees something to stop for in front."""
    global _detect
    if _detect is None:
        _detect = load_detector()
    detections = _normalise(_detect(rgb))
    forward, turn = walkway_follower(rgb)
    if should_stop(detections, rgb.shape[1], rgb.shape[0]):
        forward = 0.0
    return {"forward": forward, "turn": turn, "detections": len(detections)}
