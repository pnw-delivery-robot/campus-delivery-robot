"""What params/cart.yaml says about one sensor, from the installed copy."""
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory


def sensor(name: str) -> dict:
    return yaml.safe_load((Path(get_package_share_directory("cart_description")) / "params/cart.yaml").read_text(encoding="utf-8"))["sensors"][name]
