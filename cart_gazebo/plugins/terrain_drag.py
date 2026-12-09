"""Rolling resistance on lawn, for the Gazebo campus. Simulation only.

Why this exists: Gazebo's default physics engine (DART) has no rolling friction for a surface, and the cart's
wheels are speed-controlled, so less grip and bumps alone did not slow it on grass (three experiments on
9 Dec 2026, docs/reports/2026-12-09-grass/). Real grass costs force: the wheels sink in and bend the blades.
This system adds that force: every wheel whose centre stands over lawn is pushed back with

    F = (crr + crr_per_mps x speed) x (the weight that wheel carries), against the way the wheel moves

at the axle, which is the usual rolling-resistance model; the coefficient grows a little with speed, as
measured ones do. The weight per wheel is the standing share (the cart's centre of mass against where its
wheels are), worked out once. The lawn is the same grid of cells the turf collision mesh was built from
(tools/campus_ground.py turf_cells), so the lip, the lower grip and the drag start at one edge.

What it does to the cart: below what the tyres can pull on grass and the motors can give, nothing but more
motor effort. Above it the driven wheels spin and the cart slows until the drag has fallen to what they can
pull, so the wheel odometry reads more than the cart moves. A wheel on the lawn beside a walk pulls that side.

Loaded by Gazebo's Python system loader from the generated world:

    <plugin filename="gz-sim-python-system-loader-system" name="gz::sim::systems::PythonSystemLoader">
      <module_name>terrain_drag</module_name>
      <cells>model://pnw_ground/turf.npz</cells>   <!-- cells (H x W, 1 = lawn), x0, y1, res -->
      <crr>0.15</crr>                              <!-- estimates until someone pulls the cart with a scale -->
      <crr_per_mps>0.15</crr_per_mps>
      <model>cart</model>
    </plugin>

Gazebo finds this file through GZ_SIM_SYSTEM_PLUGIN_PATH (the cart_gazebo environment hook sets it).
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import numpy as np
from gz.math7 import Vector3d
from gz.sim8 import K_NULL_ENTITY, Link, Model, World, world_entity

FADE_BELOW_MPS = 0.05        # below this speed the force fades to zero with the speed: a standing wheel is not pushed


def find_resource(uri: str) -> Path | None:
    """model://name/file looked up in GZ_SIM_RESOURCE_PATH, or a plain path."""
    if not uri.startswith("model://"):
        return Path(uri) if Path(uri).exists() else None
    for d in os.environ.get("GZ_SIM_RESOURCE_PATH", "").split(os.pathsep):
        p = Path(d) / uri[len("model://"):]
        if d and p.exists():
            return p
    return None


def standing_loads(weight_n: float, com_xy, wheel_xy) -> list[float]:
    """The weight each wheel carries when the cart stands still on level ground: the smallest set of loads that
    adds up to the weight and balances about the centre of mass. Never negative."""
    n = len(wheel_xy)
    if n == 0:
        return []
    a = np.array([[1.0] * n, [x - com_xy[0] for x, _ in wheel_xy], [y - com_xy[1] for _, y in wheel_xy]])
    loads = np.linalg.lstsq(a, np.array([weight_n, 0.0, 0.0]), rcond=None)[0]
    loads = np.clip(loads, 0.0, None)
    return [float(v) for v in (loads * weight_n / loads.sum() if loads.sum() > 0 else np.full(n, weight_n / n))]


class TerrainDrag:
    def configure(self, entity, sdf, ecm, event_mgr):
        self.world = World(world_entity(ecm))
        self.crr = sdf.get_double("crr", 0.15)[0]
        self.crr_v = sdf.get_double("crr_per_mps", 0.0)[0]
        self.model_name = sdf.get_string("model", "cart")[0]
        uri = sdf.get_string("cells", "model://pnw_ground/turf.npz")[0]
        self.wheels, self.loads, self.cells = None, [], None
        path = find_resource(uri)
        if path is None:
            print(f"[terrain_drag] {uri} not found in GZ_SIM_RESOURCE_PATH: no rolling resistance on lawn", file=sys.stderr)
            return
        d = np.load(path)
        cells = d["cells"].astype(np.uint8)
        self.h, self.w = cells.shape
        self.cells = cells.tobytes()                   # plain bytes: one lookup per wheel per step, no numpy call
        self.x0, self.y1, self.res = float(d["x0"]), float(d["y1"]), float(d["res"])
        print(f"[terrain_drag] {int(cells.sum()) * self.res ** 2:.0f} m2 of lawn, crr {self.crr} + {self.crr_v} per m/s, model '{self.model_name}'. "
              "Simulation only.", file=sys.stderr)

    def on_lawn(self, x: float, y: float) -> bool:
        c, r = int((x - self.x0) / self.res), int((self.y1 - y) / self.res)
        return 0 <= c < self.w and 0 <= r < self.h and self.cells[r * self.w + c] == 1

    def _find_wheels(self, ecm) -> bool:
        ent = self.world.model_by_name(ecm, self.model_name)
        if ent == K_NULL_ENTITY:
            return False
        links = [Link(e) for e in Model(ent).links(ecm)]
        mass, cx, cy = 0.0, 0.0, 0.0
        for ln in links:
            inertial = ln.world_inertial(ecm)
            if inertial is None:
                return False                           # poses not there yet: try again next step
            m, p = inertial.mass_matrix().mass(), inertial.pose().pos()
            mass, cx, cy = mass + m, cx + m * p.x(), cy + m * p.y()
        wheels = [ln for ln in links if "wheel" in (ln.name(ecm) or "")]
        spots = []
        for w in wheels:
            w.enable_velocity_checks(ecm, True)
            p = w.world_pose(ecm).pos()
            spots.append((p.x(), p.y()))
        gravity = self.world.gravity(ecm)
        g = abs(gravity.z()) if gravity is not None else 9.81
        self.loads = standing_loads(mass * g, (cx / mass, cy / mass), spots)
        self.wheels = wheels
        print("[terrain_drag] " + ", ".join(f"{w.name(ecm)} {n:.0f} N" for w, n in zip(wheels, self.loads))
              + f" of {mass * g:.0f} N", file=sys.stderr)
        return True

    def pre_update(self, info, ecm):
        if self.cells is None or info.paused:
            return
        if self.wheels is None and not self._find_wheels(ecm):
            return
        for w, load in zip(self.wheels, self.loads):
            pose, v = w.world_pose(ecm), w.world_linear_velocity(ecm)
            if pose is None or v is None:
                continue
            p = pose.pos()
            if not self.on_lawn(p.x(), p.y()):
                continue
            vx, vy = v.x(), v.y()
            speed = math.hypot(vx, vy)
            k = -(self.crr + self.crr_v * speed) * load / max(speed, FADE_BELOW_MPS)
            w.add_world_force(ecm, Vector3d(k * vx, k * vy, 0.0))


def get_system():
    return TerrainDrag()
