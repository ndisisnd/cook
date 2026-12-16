# expect: lint PLW1510
import subprocess


def ls() -> None:
    subprocess.run(["/bin/ls"], timeout=10)
