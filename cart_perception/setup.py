from glob import glob

from setuptools import setup

setup(
    name="cart_perception",
    version="0.1.0",
    packages=["cart_perception"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/cart_perception"]),
        ("share/cart_perception", ["package.xml"]),
        ("share/cart_perception/launch", glob("launch/*.py")),
        ("share/cart_perception/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="campus-delivery-robot team",
    description="Perception MVP for the campus delivery cart",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={"console_scripts": [
        "lidar_obstacles = cart_perception.lidar_obstacles:main",
        "curb_detector = cart_perception.curb_detector:main",
        "camera_fusion = cart_perception.camera_fusion:main",
        "safety_monitor = cart_perception.safety_monitor:main",
        "front_clearance = cart_perception.front_clearance:main",
        "hand_drive = cart_perception.hand_drive:main",
        "stop_recorder = cart_perception.stop_recorder:main",
    ]},
)
