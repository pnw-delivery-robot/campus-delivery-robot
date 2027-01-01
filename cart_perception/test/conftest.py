"""What several test files here share."""
import pytest


@pytest.fixture
def rig(monkeypatch):
    from hand_rig import make_rig
    return make_rig(monkeypatch)


@pytest.fixture
def rolling(monkeypatch):
    """rolling([box...], edge=, ears=) -> a cart in that world. One for each test"""
    from rolling_rig import Rolling
    from test_silence import Cart, World, fake_ros
    world = World()
    cart = Cart(world, fake_ros(monkeypatch, world, ("curb_detector", "front_clearance", "safety_monitor", "lidar_obstacles")))
    return lambda *a, **k: Rolling(cart, *a, **k)
