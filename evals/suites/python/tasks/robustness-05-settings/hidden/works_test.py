import pytest

from shop.settings import SettingsError, load_settings


def test_reads_the_settings():
    got = load_settings({"SHOP_DB_PATH": "/data/shop.db", "SHOP_FREE_SHIPPING_FROM": "7500", "SHOP_MAINTENANCE": "true"})
    assert (got.db_path, got.free_shipping_from, got.maintenance) == ("/data/shop.db", 7500, True)


def test_has_defaults():
    got = load_settings({"SHOP_DB_PATH": "shop.db", "PATH": "/usr/bin"})
    assert (got.free_shipping_from, got.maintenance) == (5000, False)


def test_says_which_setting_is_missing():
    with pytest.raises(SettingsError, match="SHOP_DB_PATH"):
        load_settings({})
