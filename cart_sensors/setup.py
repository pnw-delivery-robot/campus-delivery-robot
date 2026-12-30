from glob import glob
from pathlib import Path

from setuptools import setup

NODES = sorted(Path(__file__).parent.glob("cart_sensors/*_node.py"))       # imu_node.py becomes the program "imu"

setup(
    name="cart_sensors",
    version="0.1.0",
    packages=["cart_sensors"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/cart_sensors"]),
        ("share/cart_sensors", ["package.xml"]),
        ("share/cart_sensors/launch", glob("launch/*.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="campus-delivery-robot team",
    description="Programs that send what the real cart's sensors say",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={"console_scripts": [f"{p.stem.removesuffix('_node')} = cart_sensors.{p.stem}:main" for p in NODES]},
)
