"""The cart drives through the walking people: does it get stuck?

SUMO moves the people and treats the cart as one more, wider and slower, walker they step round. The cart's speed comes
from the real cart's own stopping rule (cart_perception/core.py, with safety_monitor.py's numbers), fed with where the
people are. No sensor is simulated: the cart sees everyone, at once and without error. Simulation only.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import yaml

from campus_crowds import walk as wk

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cart_perception"))
from cart_perception import core  # noqa: E402

# safety_monitor.py's defaults
HALF_WIDTH, MARGIN, DECEL, REACT, BUFFER, RESUME = 0.265, 0.15, 0.8, 0.3, 0.6, 1.0
BODY = 0.22                             # a person's radius, as the Unity people's capsules
STEP = 0.25
STUCK = 60.0                            # seconds standing still in one go


def route(walks, start=(-52.5, 13.5), end=(-76.9, -289.8)):
    """The edges of the cart's way, Student Union to Calumet Hall (the ends of the generator's route)."""
    import networkx as nx
    near = lambda q: min(walks.G, key=lambda n: math.dist(walks.xy[n], q))  # noqa: E731
    return walks.edge_ids(nx.dijkstra_path(walks.G, near(start), near(end), weight="w0"))


def drive(net, people, ids, leave, end=(-76.9, -289.8), limit=2400.0, seed=1):
    import libsumo as traci
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    vmax, L, W = p["drivetrain"]["service_speed"], p["envelope"]["length"], p["envelope"]["width"]
    leave = round(leave / STEP) * STEP      # SUMO never starts the cart at a time between two steps
    slow_acc = p["drivetrain"]["max_accel"]
    traci.start([wk.tool("sumo"), "-n", str(net), "-r", str(people), "-b", str(max(0, leave - 900)), "--step-length", str(STEP),
                 "--seed", str(seed), "--no-step-log", "--ignore-route-errors", "--no-warnings", *wk.STRIPS])
    try:
        goal = traci.lane.getShape(f"e{ids[-1]}_0")
        goal = min((goal[0], goal[-1]), key=lambda q: math.dist(q, end))
        traci.simulationStep(leave)
        traci.vehicletype.copy("DEFAULT_PEDTYPE", "cart")
        traci.vehicletype.setLength("cart", L)
        traci.vehicletype.setWidth("cart", W)
        traci.vehicletype.setSpeedFactor("cart", 1.0)
        traci.person.add("cart", f"e{ids[0]}", 0.1, typeID="cart")
        traci.person.appendWalkingStage("cart", [f"e{i}" for i in ids], -0.1, speed=vmax)
        t, v, stood, longest, stops, held, was = 0.0, 0.0, 0.0, 0.0, 0, None, False
        met, nearest, where, track = set(), 9.0, None, []
        stop_d = core.stopping_distance(vmax, DECEL, REACT, BUFFER)
        while t < limit:
            traci.simulationStep()
            t += STEP
            here = traci.person.getIDList()
            if "cart" not in here:
                if track or t > 5:
                    break
                continue
            x, y = traci.person.getPosition("cart")
            a = math.radians(90 - traci.person.getAngle("cart"))
            c, s = math.cos(a), math.sin(a)
            pts = []
            for i in here:
                if i == "cart":
                    continue
                px, py = traci.person.getPosition(i)
                dx, dy = px - x, py - y
                if abs(dx) > 6 or abs(dy) > 6:
                    continue
                f, side = dx * c + dy * s, -dx * s + dy * c
                gap = math.hypot(f + L / 2, side) - BODY
                nearest = min(nearest, gap)
                if gap < 3:
                    met.add(i)
                # the nearest point of the person's round body inside the corridor ahead of the front bumper
                over = abs(side) - (HALF_WIDTH + MARGIN)
                if over < BODY and f > 0:
                    pts.append((max(1e-3, f - math.sqrt(BODY ** 2 - max(0.0, over) ** 2)), 0.0))
            clear = core.corridor_min_distance(pts, 0.0, HALF_WIDTH + MARGIN)
            scale = core.speed_scale(clear, stop_d, 2 * stop_d + 1.0)
            if scale == 0.0:
                held, blocked = 0.0, True
            elif held is not None:
                held += STEP
                blocked = held < RESUME
                held = held if blocked else None
            else:
                blocked = False
            want = 0.0 if blocked else vmax * scale
            v = max(want, v - 2.5 * STEP) if want < v else min(want, v + slow_acc * STEP)
            traci.person.setSpeed("cart", max(v, 1e-3))
            stops += blocked and not was
            was = blocked
            stood = stood + STEP if v < 0.05 else 0.0
            if stood > longest:
                longest, where = stood, (round(x, 1), round(y, 1))
            track.append((round(t, 2), round(x, 2), round(y, 2), round(v, 2)))
        # arrived only if its last place is the end of the way: a cart SUMO dropped early must never count as a good trip
        done = bool(track) and math.dist(track[-1][1:3], goal) < 3.0
        return {"arrived": done, "seconds": round(t, 1), "stops": int(stops), "longest_stand_s": round(longest, 1),
                "longest_stand_at": where, "people_within_3m": len(met), "nearest_person_m": round(nearest, 2)}, track
    finally:
        traci.close()


def main():
    print(json.dumps({"stopping_distance_m": core.stopping_distance(0.8, DECEL, REACT, BUFFER)}))


if __name__ == "__main__":
    main()
