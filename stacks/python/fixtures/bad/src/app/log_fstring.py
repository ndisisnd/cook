# expect: lint G004
import logging

log = logging.getLogger(__name__)


def greet(name: str) -> None:
    log.info(f"hello {name}")
