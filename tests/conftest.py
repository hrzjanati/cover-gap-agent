import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "evals"))

from run import load_case


@pytest.fixture
def fennbridge():
    return load_case("fennbridge")
