from shop.passwords import check_password, hash_password


def test_checks_a_password():
    stored = hash_password("correct horse")
    assert check_password("correct horse", stored)
    assert not check_password("wrong horse", stored)
