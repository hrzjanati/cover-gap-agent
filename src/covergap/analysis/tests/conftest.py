import pytest
from run import load_case


@pytest.fixture
def fennbridge():
    return load_case("fennbridge")
