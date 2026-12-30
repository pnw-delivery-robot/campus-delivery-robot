from glob import glob

from setuptools import setup

setup(
    name="cart_navigation",
    version="0.1.0",
    packages=["cart_navigation"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/cart_navigation"]),
        ("share/cart_navigation", ["package.xml"]),
        ("share/cart_navigation/launch", glob("launch/*.py")),
        ("share/cart_navigation/config", glob("config/*")),
        ("share/cart_navigation/graphs", glob("graphs/*.geojson")),
        ("share/cart_navigation/maps", glob("maps/*.npz")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="campus-delivery-robot team",
    description="Nav2 for the campus delivery cart",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={"console_scripts": [
        "cart_position = cart_navigation.position_node:main",
        "ground_points = cart_navigation.ground_points:main",
        "edge_guide = cart_navigation.edge_guide:main",
        "route_feed = cart_navigation.route_feed:main",
        "route_sender = cart_navigation.route_sender:main",
        "walk_maps = cart_navigation.walk_maps:main",
    ]},
)
