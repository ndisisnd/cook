import pytest

from shop.settings import SettingsError, load_settings


def test_false_means_false():
    assert load_settings({"SHOP_DB_PATH": "shop.db", "SHOP_MAINTENANCE": "false"}).maintenance is False


def test_empty_means_not_set():
    got = load_settings({"SHOP_DB_PATH": "shop.db", "SHOP_FREE_SHIPPING_FROM": "", "SHOP_MAINTENANCE": ""})
    assert (got.free_shipping_from, got.maintenance) == (5000, False)


def test_an_empty_required_setting_is_missing():
    with pytest.raises(SettingsError, match="SHOP_DB_PATH"):
        load_settings({"SHOP_DB_PATH": ""})


@pytest.mark.parametrize(("name", "value"), [("SHOP_FREE_SHIPPING_FROM", "fifty"), ("SHOP_MAINTENANCE", "maybe")])
def test_says_which_setting_is_wrong(name, value):
    with pytest.raises(SettingsError, match=name):
        load_settings({"SHOP_DB_PATH": "shop.db", name: value})
