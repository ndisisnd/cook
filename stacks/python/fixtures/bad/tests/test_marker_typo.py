# expect: test 'critrion' not found in `markers`
import pytest


@pytest.mark.critrion(id="ITEMS-1.1")
def test_tagged():
    assert True
