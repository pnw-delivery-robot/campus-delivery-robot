"""The optional detector adapter: absent package, a fake `perception` with each detection shape."""

import sys
import types

import numpy as np
import pytest

from unity_bridge import perception_adapter as pa


@pytest.fixture(autouse=True)
def fresh_adapter(monkeypatch):
    monkeypatch.setattr(pa, "_detect", None)


def frame(width=90, height=60):
    rgb = np.zeros((height, width, 3), np.uint8)
    rgb[36:, 30:60] = 200  # a walk straight ahead, so the base model drives forward
    return rgb


def test_missing_package_says_what_to_do(monkeypatch):
    monkeypatch.setitem(sys.modules, "perception", None)  # makes the import fail
    with pytest.raises(ImportError, match="pnw-delivery-robot/perception"):
        pa.drive(frame())


def test_package_without_detect(monkeypatch):
    monkeypatch.setitem(sys.modules, "perception", types.ModuleType("perception"))
    with pytest.raises(AttributeError, match="detect"):
        pa.drive(frame())


def _install(monkeypatch, detections):
    mod = types.ModuleType("perception")
    mod.detect = lambda rgb: detections
    monkeypatch.setitem(sys.modules, "perception", mod)


def test_no_detections_drives_like_the_base_model(monkeypatch):
    _install(monkeypatch, [])
    out = pa.drive(frame())
    assert out["forward"] > 0 and out["detections"] == 0


def test_big_person_in_front_stops(monkeypatch):
    _install(monkeypatch, [{"label": "person", "score": 0.9, "box": (30, 10, 60, 50)}])
    assert pa.drive(frame())["forward"] == 0.0


def test_small_or_side_or_unsure_detections_do_not_stop(monkeypatch):
    _install(monkeypatch, [{"label": "person", "score": 0.9, "box": (40, 10, 45, 15)},       # small
                           {"class_name": "person", "confidence": 0.9, "xyxy": (0, 0, 25, 60)},  # left edge
                           {"label": "person", "score": 0.2, "box": (30, 10, 60, 50)},       # unsure
                           {"label": "car", "score": 0.9, "box": (30, 10, 60, 50)}])         # not a stop class
    assert pa.drive(frame())["forward"] > 0


def test_supervision_like_detections(monkeypatch):
    det = types.SimpleNamespace(xyxy=np.array([[30, 10, 60, 50]], float), confidence=np.array([0.8]),
                                class_id=np.array([0]), data={"class_name": np.array(["person"])})
    _install(monkeypatch, det)
    assert pa.drive(frame())["forward"] == 0.0
