# expect: lint S602
import subprocess


def run(cmd: str) -> None:
    subprocess.run(cmd, shell=True, check=True, timeout=10)
