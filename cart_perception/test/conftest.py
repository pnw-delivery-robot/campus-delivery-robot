"""What several test files here share."""
import pytest


@pytest.fixture
def rig(monkeypatch):
    from hand_rig import make_rig
    return make_rig(monkeypatch)
