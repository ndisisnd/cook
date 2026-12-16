# expect: lint PGH004 + pattern suppression-needs-reason
import subprocess


def ls(cmd: str) -> None:
    subprocess.run(cmd, shell=True, check=True, timeout=10)  # noqa
