# expect: lint LOG015
import logging


def greet() -> None:
    logging.info("hello")
