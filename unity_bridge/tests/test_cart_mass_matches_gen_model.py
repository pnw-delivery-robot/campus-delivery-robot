"""CartConfig.TryTotalMassAndCom (C#, run under Mono) gives what tools/gen_model.py mass_and_com gives."""

import importlib.util

import pytest

from .conftest import REPO


def test_csharp_mass_and_com_equal_gen_model(golden):
    if "cart_json" not in golden:
        pytest.skip("the golden file was made without a cart.json")
    path = REPO / "tools" / "gen_model.py"
    if not path.exists():
        pytest.skip("no tools/gen_model.py")
    pytest.importorskip("yaml")
    spec = importlib.util.spec_from_file_location("gen_model_for_test", path)
    gen_model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen_model)

    i = golden["cart_json"]["inputs"]
    params = {
        "body": {"mass": i["body_mass"], "com": i["body_com"]},
        "wheel": {"mass": i["wheel_mass"], "radius": i["wheel_radius"]},
        "drivetrain": {"track_width": i["track_width"]},
        "caster": {"pin_x": i["caster_pin_x"], "pin_y": i["caster_pin_y"], "radius": i["caster_radius"],
                   "trail": i["caster_trail"], "wheel_mass": i["caster_wheel_mass"],
                   "fork_mass": i["caster_fork_mass"]},
    }
    total, com = gen_model.mass_and_com(params)
    assert golden["cart_json"]["total_mass"] == pytest.approx(total, rel=1e-6)
    assert golden["cart_json"]["com_base_link"] == pytest.approx(com, abs=1e-6)
