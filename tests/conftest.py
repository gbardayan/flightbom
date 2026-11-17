import os

import pytest

from flightbom.kb import default_kb

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture(scope="session")
def kb():
    return default_kb()


@pytest.fixture
def fixture():
    return lambda name: os.path.join(FIXTURES, name)
