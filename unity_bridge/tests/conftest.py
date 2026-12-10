import json
import pathlib

import pytest

TESTS = pathlib.Path(__file__).resolve().parent
BRIDGE = TESTS.parent
REPO = BRIDGE.parent
CSHARP_BRIDGE = REPO / "unity" / "com.pnw.campus-sim" / "Runtime" / "Bridge"
GOLDEN = TESTS / "data" / "csharp_golden.json"


@pytest.fixture(scope="session")
def golden():
    """Bytes written by the C# side under Mono (tests/csharp/run.sh). See Harness.cs for what each entry is."""
    return json.loads(GOLDEN.read_text())


@pytest.fixture(scope="session")
def csharp_bridge():
    if not CSHARP_BRIDGE.is_dir():
        pytest.skip(f"no C# bridge at {CSHARP_BRIDGE}")
    return CSHARP_BRIDGE
