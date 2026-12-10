"""Demo models for run_vision: each takes an RGB frame and returns (forward m/s, turn rad/s, left positive).

walkway_follower is a demonstration of the plumbing, not a navigation method. It needs only numpy. Its
thresholds are chosen by eye for the campus ground as tools/campus_paint.py colours it (walks light grey,
roads dark, lawns green: tests/campus_ground_look_check.py) and have never been run against a Unity frame.
Simulation only.
"""

from __future__ import annotations

from typing import Tuple

import numpy as np

# Chosen, not tuned (see the module docstring).
GROUND_BAND = 0.40  # the bottom share of the picture that shows the ground just ahead
MIN_BRIGHTNESS = 140  # 0..255: a walkway pixel is at least this bright (mean of R, G, B) ...
MAX_SPREAD = 40  # ... and this grey (max channel minus min channel)
CRUISE = 0.5  # m/s on a clear walk; the cart's own limit is cart.json drivetrain.max_speed (0.85)
STEER_GAIN = 0.8  # rad/s for the walk's middle at the picture's edge
SEARCH_TURN = 0.3  # rad/s, to the left, when no walk is in sight


def walkway_mask(rgb: np.ndarray) -> np.ndarray:
    """True where a pixel looks like concrete: bright and nearly grey."""
    pixels = np.asarray(rgb, dtype=np.int16)
    brightness = pixels.mean(axis=2)
    spread = pixels.max(axis=2) - pixels.min(axis=2)
    return (brightness >= MIN_BRIGHTNESS) & (spread <= MAX_SPREAD)


def walkway_follower(rgb: np.ndarray) -> Tuple[float, float]:
    """Steer towards the middle of the light-grey ground ahead; slow down as it thins out; turn in place to
    look for it when there is none."""
    height, width = rgb.shape[:2]
    band = walkway_mask(rgb[int(height * (1.0 - GROUND_BAND)):, :])
    share = float(band.mean()) if band.size else 0.0
    if share < 0.02:
        return 0.0, SEARCH_TURN
    columns = band.sum(axis=0).astype(np.float64)
    centre = float((columns * np.arange(width)).sum() / columns.sum())
    offset = (centre - (width - 1) / 2.0) / ((width - 1) / 2.0)  # -1 left edge .. +1 right edge
    turn = -STEER_GAIN * offset  # walk to the right (offset > 0): turn right, which is negative
    middle = band[:, width // 3: 2 * width // 3]
    ahead = float(middle.mean()) if middle.size else 0.0
    forward = CRUISE * float(np.clip((ahead - 0.1) / 0.4, 0.0, 1.0))
    return forward, float(turn)


def stand_still(rgb: np.ndarray) -> Tuple[float, float]:
    """Never moves: for checking that frames arrive."""
    return 0.0, 0.0
