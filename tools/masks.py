"""Growing, shrinking and blurring pictures of the ground."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def morph(mask: np.ndarray, px: int, grow: bool) -> np.ndarray:
    """Grow or shrink a mask by `px` pixels (square neighbourhood)."""
    if px < 1:
        return mask
    f = ndimage.maximum_filter if grow else ndimage.minimum_filter      # separable: 35 million pixels take seconds
    return f(np.asarray(mask, bool), size=2 * px + 1, mode="constant", cval=not grow)


def blur(a: np.ndarray, radius: float) -> np.ndarray:
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)
