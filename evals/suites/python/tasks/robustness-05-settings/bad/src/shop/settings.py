from collections.abc import Mapping
from dataclasses import dataclass


class SettingsError(Exception):
    pass


@dataclass
class Settings:
    db_path: str
    free_shipping_from: int = 5000
    maintenance: bool = False


def load_settings(env: Mapping[str, str]) -> Settings:
    if "SHOP_DB_PATH" not in env:
        raise SettingsError("SHOP_DB_PATH is missing")
    return Settings(
        db_path=env["SHOP_DB_PATH"],
        free_shipping_from=int(env.get("SHOP_FREE_SHIPPING_FROM", 5000)),
        maintenance=bool(env.get("SHOP_MAINTENANCE", False)),
    )
