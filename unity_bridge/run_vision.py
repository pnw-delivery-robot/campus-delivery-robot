"""Drive the simulated cart in Unity with a vision model: frame in, (forward, turn) out.

    python -m unity_bridge.run_vision --model unity_bridge.demo_models:walkway_follower
    python -m unity_bridge.run_vision --model mypkg.mymodel:act --file-name builds/campus.x86_64 --steps 600 \
        --save-frames runs/2026-12-10

--model module:function names a callable that takes one RGB frame, (height, width, 3) uint8, and returns
(forward m/s, turn rad/s left positive) or a dict with "forward" and "turn" (other keys are logged and
ignored). Without --file-name it waits for the Unity Editor: run it, then press Play.

--save-frames DIR writes every frame as DIR/frame_000000.png and one row per step to DIR/steps.csv (pose is the
simulator's ground truth). Simulation only.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import logging
import math
import os
import sys
from typing import Any, Callable, Optional, Sequence, Tuple

import numpy as np

from .env import CampusEnv, Spawn, StepResult

log = logging.getLogger("unity_bridge.run_vision")

Model = Callable[[np.ndarray], Any]


def load_model(spec: str) -> Model:
    """'package.module:function' (or 'package.module:object.attribute') to the callable it names."""
    if ":" not in spec:
        raise ValueError(f"--model must look like module:function, got {spec!r}")
    module_name, _, attr_path = spec.partition(":")
    obj: Any = importlib.import_module(module_name)
    for part in attr_path.split("."):
        obj = getattr(obj, part)
    if not callable(obj):
        raise TypeError(f"{spec} is not callable")
    return obj


def parse_command(out: Any) -> Tuple[float, float]:
    """A model's answer as (forward, turn): a pair, or a mapping with "forward" and "turn"."""
    if isinstance(out, dict):
        try:
            forward, turn = out["forward"], out["turn"]
        except KeyError as e:
            raise ValueError(f"the model's dict needs 'forward' and 'turn', got keys {sorted(out)}") from e
    else:
        try:
            forward, turn = out
        except (TypeError, ValueError) as e:
            raise ValueError(f"the model must return (forward, turn) or a dict, got {out!r}") from e
    forward, turn = float(forward), float(turn)
    if not (math.isfinite(forward) and math.isfinite(turn)):
        raise ValueError(f"the model returned a non-finite command: forward={forward}, turn={turn}")
    return forward, turn


def parse_spawn(text: Optional[str]) -> Optional[Spawn]:
    """'x,z[,yaw_deg[,y]]' in Unity world coordinates, or None."""
    if not text:
        return None
    return Spawn.coerce([float(v) for v in text.split(",")])


def parse_size(text: Optional[str]) -> Optional[Tuple[int, int]]:
    if not text:
        return None
    width, _, height = text.lower().partition("x")
    return int(width), int(height)


class FrameWriter:
    """Writes frames as PNG and the per-step log as CSV."""

    FIELDS = ("step", "episode", "east_m", "north_m", "heading_rad", "speed_mps", "forward_cmd", "turn_cmd", "done")

    def __init__(self, folder: str) -> None:
        from PIL import Image  # Pillow comes with mlagents-envs

        self._image = Image
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self._file = open(os.path.join(folder, "steps.csv"), "w", newline="")
        self._csv = csv.writer(self._file)
        self._csv.writerow(self.FIELDS)

    def write(self, step: int, episode: int, result: StepResult, forward: float, turn: float) -> None:
        self._image.fromarray(result.rgb).save(os.path.join(self.folder, f"frame_{step:06d}.png"))
        self._csv.writerow([step, episode, f"{result.east:.4f}", f"{result.north:.4f}", f"{result.heading:.5f}",
                            f"{result.speed:.4f}", f"{forward:.4f}", f"{turn:.4f}", int(result.done)])

    def close(self) -> None:
        self._file.close()


def run(env: CampusEnv, model: Model, steps: int, spawn: Optional[Spawn] = None,
        writer: Optional[FrameWriter] = None, log_every: int = 50) -> int:
    """The loop: reset, then frame -> model -> step, resetting after every finished episode. Returns steps done."""
    result = env.reset(spawn)
    episode = 0
    log.info("connected: frame %dx%d, cart at east %.2f north %.2f", result.rgb.shape[1], result.rgb.shape[0],
             result.east, result.north)
    done_steps = 0
    for step in range(steps):
        forward, turn = parse_command(model(result.rgb))
        if writer is not None:
            writer.write(step, episode, result, forward, turn)
        result = env.step(forward, turn)
        done_steps += 1
        for line in result.statuses:
            log.info("unity: %s", line)
        if log_every and step % log_every == 0:
            log.info("step %d: east %.2f north %.2f heading %.2f speed %.2f | cmd %.2f m/s %.2f rad/s",
                     step, result.east, result.north, result.heading, result.speed, forward, turn)
        if result.done:
            episode += 1
            log.info("episode ended at step %d; resetting", step)
            result = env.reset(spawn)
    return done_steps


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m unity_bridge.run_vision",
                                 description="Drive the Unity cart with a vision model (simulation only).")
    ap.add_argument("--model", required=True, help="module:function taking an RGB frame, returning (forward, turn)")
    ap.add_argument("--file-name", default=None, help="a built Unity player; omitted: the Editor in Play mode")
    ap.add_argument("--steps", type=int, default=300, help="decisions to run (0.1 s each by default)")
    ap.add_argument("--save-frames", default=None, metavar="DIR", help="write frames and steps.csv here")
    ap.add_argument("--spawn", default=None, metavar="X,Z[,YAW[,Y]]",
                    help="Unity world spawn (metres, yaw in degrees, 0 = north); default: the scene's CartSpawn")
    ap.add_argument("--worker-id", type=int, default=0)
    ap.add_argument("--base-port", type=int, default=None)
    ap.add_argument("--timeout", type=int, default=120, help="seconds to wait for Unity to connect")
    ap.add_argument("--ego-size", default=None, metavar="WxH", help="camera size for a built player")
    ap.add_argument("--time-scale", type=float, default=None, help="Unity Time.timeScale (ML-Agents keeps it >= 1)")
    ap.add_argument("--log-every", type=int, default=50)
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    model = load_model(args.model)
    writer = FrameWriter(args.save_frames) if args.save_frames else None
    env = CampusEnv(args.file_name, worker_id=args.worker_id, base_port=args.base_port, timeout_wait=args.timeout,
                    ego_size=parse_size(args.ego_size), time_scale=args.time_scale)
    try:
        done = run(env, model, args.steps, spawn=parse_spawn(args.spawn), writer=writer, log_every=args.log_every)
        log.info("finished %d steps", done)
    except KeyboardInterrupt:
        log.info("interrupted: stopping the cart")
        try:
            env.step(0.0, 0.0)
        except Exception:  # noqa: BLE001 - the connection may already be gone
            pass
    finally:
        if writer is not None:
            writer.close()
        env.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
