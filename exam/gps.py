"""The GPS receiver on the mast: centimetres under an open sky, metres near walls and saying so, nothing under a roof, and on order also
gaps and lies. SIMULATION ONLY.

`fixed` is what the receiver claims. A lie is a fix that claims centimetres and is off by more; the trip says when, where to and how slowly.
"""
from __future__ import annotations

import math

import numpy as np

EVERY = 0.2                                            # s between fixes; params/cart.yaml says 5 a second
WHITE = 0.014                                          # m, the receiver's own noise on each axis (params/cart.yaml)
SLOWLY = 20.0                                          # s over which the slow error of a good fix changes. Assumed
CLAIMS_CM, CLAIMS_M = 0.02**2, 0.4                        # m2 on x and y; position_node.py takes under 0.1 for a centimetre fix
JUMPS = 1 / 12                                         # per s: how often a bad fix jumps by metres. Assumed (round 1 of the position work)


class Gps:
    def __init__(self, plan: dict, seed: int):
        self.plan, self.g = plan, np.random.default_rng([seed, 31])
        up = np.radians(np.repeat([15, 30, 45, 60, 75], 16))
        round_ = np.tile(np.arange(16) * math.pi / 8, 5)
        self.sky = np.c_[np.cos(up) * np.cos(round_), np.cos(up) * np.sin(round_), np.sin(up)]
        self.weight = np.cos(up) / np.cos(up).sum()
        self.slow, self.rough = self.g.normal(size=2), self.g.normal(size=2)
        self.jump, self.jump_left, self.not_yet = np.zeros(2), 0.0, 0.0
        self.gaps = [{**q, "from": None} for q in plan["gaps"]]
        self.lies = [{**q, "from": None} for q in plan["lies"]]
        self.word = "fixed"                             # what is true of the last fix: fixed, float, none (roof), gap, lie. For the score only

    @staticmethod
    def _running(planned: list[dict], t: float, s: float) -> dict | None:
        """The planned event that is on now. It starts when the cart comes to its metre and lasts its seconds."""
        for q in planned:
            if q["from"] is None and s >= q["at_m"]:
                q["from"] = t
            if q["from"] is not None and t - q["from"] < q["seconds"]:
                return q
        return None

    def fix(self, t: float, s: float, antenna: np.ndarray, cast) -> tuple[np.ndarray, float] | None:
        """-> x and y, and the variance the receiver claims; None: no fix. cast: Campus.cast, for what hides the sky"""
        gap, lie = self._running(self.gaps, t, s), self._running(self.lies, t, s)
        r, crown = cast(np.repeat(antenna[None], len(self.sky), 0), self.sky)
        hit = np.isfinite(r)
        roof = (hit & ~crown)[48:].mean() > .8
        hidden = float((hit * np.where(crown, .5, 1.0)) @ self.weight) > self.plan["sky_limit"]
        k = math.exp(-EVERY / SLOWLY)
        self.slow = self.slow * k + self.g.normal(size=2) * math.sqrt(1 - k * k)
        self.rough = self.rough * .99 + self.g.normal(size=2) * math.sqrt(1 - .99**2)
        good = antenna[:2] + self.slow * self.plan["wander_m"] / math.sqrt(2) + self.g.normal(size=2) * WHITE
        if gap or roof:
            self.word, self.not_yet, self.jump = "gap" if gap else "none", self.plan["refix_s"], np.zeros(2)
            return None
        self.not_yet = max(0.0, self.not_yet - EVERY)
        if lie:
            self.word = "lie"
            size = lie["offset_m"] * min(1.0, (t - lie["from"]) / max(lie["growth_s"], 1e-6))
            a = math.radians(lie["bearing_deg"])
            return good + size * np.array([math.cos(a), math.sin(a)]), CLAIMS_CM
        if hidden or self.not_yet > 0:
            self.word = "float"
            self.jump_left -= EVERY
            if self.jump_left <= 0:
                self.jump = np.zeros(2)
                if self.g.random() < EVERY * JUMPS:
                    a = self.g.uniform(0, 2 * math.pi)
                    self.jump, self.jump_left = self.g.uniform(1, 5) * np.array([math.cos(a), math.sin(a)]), self.g.uniform(3, 12)
            return antenna[:2] + self.rough * .5 + self.jump, CLAIMS_M
        self.word = "fixed"
        return good, CLAIMS_CM
