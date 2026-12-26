import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # so that it also runs from the top of the repo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cart_perception"))     # test_wheel_watch.py compares with core.WheelFault

CART = yaml.safe_load((Path(__file__).resolve().parents[2] / "params/cart.yaml").read_text())
