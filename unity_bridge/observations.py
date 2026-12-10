"""Turning ML-Agents observations into what a vision model expects.

How a camera picture travels (checked in the source of com.unity.ml-agents 4.2.0 and mlagents-envs 1.1.0):
  Unity  Sensors/CameraSensor.cs renders the camera into a width x height texture, 8 bits a channel (RGB24),
         and sends it as a PNG; its ObservationSpec is Visual(channels, height, width): channels first.
  Python mlagents_envs/rpc_utils.py process_pixels decodes the PNG with Pillow, divides by 255.0 and moves the
         channel axis to the front; steps_from_proto stacks the agents. DecisionSteps.obs[i] is float32 in
         [0, 1] with shape (n_agents, 3, height, width).
visual_to_rgb undoes the last two steps exactly: (height, width, 3) uint8, the bytes Unity encoded.
"""

from __future__ import annotations

from typing import Sequence, Tuple

import numpy as np

from . import contract


def visual_to_rgb(obs: np.ndarray) -> np.ndarray:
    """One camera observation, (3, H, W) or (1, 3, H, W) float in [0, 1], as (H, W, 3) uint8.

    One channel (grayscale) is repeated to three; a fourth channel is dropped. uint8 input is passed through.
    The float to byte step rounds to nearest, so the bytes Unity sent come back unchanged (tested for all 256
    values; for the float32 values rpc_utils makes, truncating happens to give the same bytes too).
    """
    a = np.asarray(obs)
    if a.ndim == 4:
        if a.shape[0] != 1:
            raise ValueError(f"expected one agent's picture, got a batch of {a.shape[0]}")
        a = a[0]
    if a.ndim != 3:
        raise ValueError(f"expected (channels, height, width), got shape {a.shape}")
    channels = a.shape[0]
    if channels == 1:
        a = np.repeat(a, 3, axis=0)
    elif channels >= 3:
        a = a[:3]
    else:
        raise ValueError(f"expected 1, 3 or 4 channels first, got shape {a.shape}")
    hwc = np.transpose(a, (1, 2, 0))
    if hwc.dtype == np.uint8:
        return np.ascontiguousarray(hwc)
    return np.clip(np.rint(hwc.astype(np.float32) * 255.0), 0, 255).astype(np.uint8)


def rgb_to_visual(rgb: np.ndarray) -> np.ndarray:
    """The inverse, for tests and fakes: (H, W, 3) uint8 to (3, H, W) float32 in [0, 1], as rpc_utils makes it."""
    return np.moveaxis(np.asarray(rgb, dtype=np.float32) / 255.0, -1, 0)


def observation_indices(observation_specs: Sequence) -> Tuple[int, int]:
    """(index of the "ego" picture, index of the 4-number vector) in a BehaviorSpec's observation_specs.

    ML-Agents sorts sensors by name, so today they are 0 and 1; looking them up by name keeps working if a
    sensor is added. Raises with the names it found when one is missing.
    """
    ego = vector = None
    for i, spec in enumerate(observation_specs):
        shape = tuple(spec.shape)
        if spec.name == contract.EGO_SENSOR_NAME and len(shape) == 3:
            ego = i
        elif spec.name == contract.VECTOR_SENSOR_NAME and shape == (contract.VECTOR_OBSERVATION_SIZE,):
            vector = i
    if ego is None or vector is None:
        found = [(s.name, tuple(s.shape)) for s in observation_specs]
        raise RuntimeError(
            f"the behaviour lacks the {contract.EGO_SENSOR_NAME!r} picture or the "
            f"{contract.VECTOR_SENSOR_NAME!r} vector; it has {found}. Is the scene's cart built with "
            "PNW > Add Cart To Scene, and is CartCameraRig's ObservationStacks 1?"
        )
    return ego, vector
