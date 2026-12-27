from collections.abc import Mapping
from dataclasses import dataclass


class SettingsError(Exception):
    """A setting is missing or wrong. The text says which one."""


@dataclass(frozen=True)
class Settings:
    db_path: str
    free_shipping_from: int
    maintenance: bool


def load_settings(env: Mapping[str, str]) -> Settings:
    db_path = env.get("SHOP_DB_PATH")
    if not db_path:
        raise SettingsError("SHOP_DB_PATH is not set")

    cents = env.get("SHOP_FREE_SHIPPING_FROM") or "5000"
    try:
        free_shipping_from = int(cents)
    except ValueError as e:
        raise SettingsError(f"SHOP_FREE_SHIPPING_FROM must be whole cents, not {cents!r}") from e

    maintenance = (env.get("SHOP_MAINTENANCE") or "false").lower()
    if maintenance not in ("true", "false"):
        raise SettingsError(f"SHOP_MAINTENANCE must be true or false, not {maintenance!r}")
    return Settings(db_path, free_shipping_from, maintenance == "true")
