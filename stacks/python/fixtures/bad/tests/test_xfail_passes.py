# expect: test XPASS(strict)
import pytest


@pytest.mark.xfail(reason="bug 12")
def test_known_bug():
    assert True
