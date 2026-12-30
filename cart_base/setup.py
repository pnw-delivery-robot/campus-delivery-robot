from glob import glob

from setuptools import setup

setup(
    name="cart_base",
    version="0.1.0",
    packages=["cart_base"],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/cart_base"]),
        ("share/cart_base", ["package.xml"]),
        ("share/cart_base/launch", glob("launch/*.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="campus-delivery-robot team",
    description="The motor board: driver, wheel and brake checks, and the program that sends /odom",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={"console_scripts": ["wheels = cart_base.wheels_node:main"]},
)
