"""Read params/cart.yaml, the single source of truth, in millimetres for CAD.

Call load() inside a model body: the file is then an input of the run, so editing the
params rebuilds exactly the models that read them.
"""
from pathlib import Path

import yaml

PARAMS_FILE = Path(__file__).resolve().parents[3] / "params" / "cart.yaml"


def load() -> dict:
    return yaml.safe_load(PARAMS_FILE.read_text())


def mm(metres: float) -> float:
    return float(metres) * 1000.0
