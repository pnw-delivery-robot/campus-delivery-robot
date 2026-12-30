"""The cart drives through the walking people: does it get stuck?

SUMO moves the people and treats the cart as one more, wider and slower, walker they step round. The cart's speed comes
from the real cart's own stopping rule (cart_perception/core.py, with safety_monitor.py's numbers), fed with where the
people are. No sensor is simulated: the cart sees everyone, at once and without error. Simulation only.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import yaml

from campus_crowds import walk as wk

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cart_perception"))
from cart_perception import core  # noqa: E402 - found through the path above

CART = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
HALF_WIDTH, BRAKE = CART["footprint"]["half_width"], CART["drivetrain"]["max_decel"]
# safety_monitor.py's defaults. DECEL is the braking it counts on, weaker than BRAKE on purpose
MARGIN, DECEL, REACT, BUFFER, RESUME = 0.15, 0.8, 0.3, 0.6, 1.0
BODY = 0.22                             # a person's radius, as the Unity people's capsules
STEP = 0.25
STUCK = 60.0                            # seconds standing still in one go


def route(walks, start=(-52.5, 13.5), end=(-76.9, -289.8)):
    """The edges of the cart's way, Student Union to Calumet Hall (the ends of the generator's route)."""
    import networkx as nx

    def near(q):
        return min(walks.G, key=lambda n: math.dist(walks.xy[n], q))
    return walks.edge_ids(nx.dijkstra_path(walks.G, near(start), near(end), weight="w0"))


class StopRule:
    """The real cart's: slow down near somebody, stop, and start again a second after the way is free."""

    def __init__(self, vmax, accel):
        self.vmax, self.accel = vmax, accel
        self.stop_at = core.stopping_distance(vmax, DECEL, REACT, BUFFER)
        self.speed, self.free_for, self.blocked, self.stops = 0.0, None, False, 0

    def step(self, ahead):
        clear = core.corridor_min_distance(ahead, 0.0, HALF_WIDTH + MARGIN)
        scale = core.speed_scale(clear, self.stop_at, 2 * self.stop_at + 1.0)
        was = self.blocked
        if scale == 0.0:
            self.free_for, self.blocked = 0.0, True
        elif self.free_for is not None:
            self.free_for += STEP
            self.blocked = self.free_for < RESUME
            if not self.blocked:
                self.free_for = None
        else:
            self.blocked = False
        want = 0.0 if self.blocked else self.vmax * scale
        if want < self.speed:
            self.speed = max(want, self.speed - BRAKE * STEP)
        else:
            self.speed = min(want, self.speed + self.accel * STEP)
        self.stops += self.blocked and not was
        return self.speed


def around(person, length):
    """-> (who is within 3 m, the smallest gap, the points of people's round bodies in the corridor ahead of the front bumper)."""
    x, y = person.getPosition("cart")
    a = math.radians(90 - person.getAngle("cart"))
    c, s = math.cos(a), math.sin(a)
    near, nearest, ahead = set(), 9.0, []
    for i in person.getIDList():
        px, py = person.getPosition(i)
        dx, dy = px - x, py - y
        if i == "cart" or abs(dx) > 6 or abs(dy) > 6:
            continue
        f, side = dx * c + dy * s, -dx * s + dy * c
        gap = math.hypot(f + length / 2, side) - BODY
        nearest = min(nearest, gap)
        if gap < 3:
            near.add(i)
        over = abs(side) - (HALF_WIDTH + MARGIN)
        if over < BODY and f > 0:
            ahead.append((max(1e-3, f - math.sqrt(BODY ** 2 - max(0.0, over) ** 2)), 0.0))
    return near, nearest, ahead


def drive(net, people, ids, leave, end=(-76.9, -289.8), limit=2400.0, seed=1):
    import libsumo as traci
    length = CART["envelope"]["length"]
    rule = StopRule(CART["drivetrain"]["service_speed"], CART["drivetrain"]["max_accel"])
    leave = round(leave / STEP) * STEP      # SUMO never starts the cart at a time between two steps
    traci.start([wk.tool("sumo"), "-n", str(net), "-r", str(people), "-b", str(max(0, leave - 900)), "--step-length", str(STEP),
                 "--seed", str(seed), "--no-step-log", "--ignore-route-errors", "--no-warnings", *wk.STRIPS])
    try:
        goal = traci.lane.getShape(f"e{ids[-1]}_0")
        goal = min((goal[0], goal[-1]), key=lambda q: math.dist(q, end))
        traci.simulationStep(leave)
        traci.vehicletype.copy("DEFAULT_PEDTYPE", "cart")
        traci.vehicletype.setLength("cart", length)
        traci.vehicletype.setWidth("cart", CART["envelope"]["width"])
        traci.vehicletype.setSpeedFactor("cart", 1.0)
        traci.person.add("cart", f"e{ids[0]}", 0.1, typeID="cart")
        traci.person.appendWalkingStage("cart", [f"e{i}" for i in ids], -0.1, speed=rule.vmax)
        t, stood, longest = 0.0, 0.0, 0.0
        met, nearest, where, track = set(), 9.0, None, []
        while t < limit:
            traci.simulationStep()
            t += STEP
            if "cart" not in traci.person.getIDList():
                if track or t > 5:
                    break
                continue
            x, y = traci.person.getPosition("cart")
            near, gap, ahead = around(traci.person, length)
            met |= near
            nearest = min(nearest, gap)
            v = rule.step(ahead)
            traci.person.setSpeed("cart", max(v, 1e-3))
            stood = stood + STEP if v < 0.05 else 0.0
            if stood > longest:
                longest, where = stood, (round(x, 1), round(y, 1))
            track.append((round(t, 2), round(x, 2), round(y, 2), round(v, 2)))
        # arrived only if its last place is the end of the way: a cart SUMO dropped early must never count as a good trip
        done = bool(track) and math.dist(track[-1][1:3], goal) < 3.0
        return {"arrived": done, "seconds": round(t, 1), "stops": int(rule.stops), "longest_stand_s": round(longest, 1),
                "longest_stand_at": where, "people_within_3m": len(met), "nearest_person_m": round(nearest, 2)}, track
    finally:
        traci.close()
