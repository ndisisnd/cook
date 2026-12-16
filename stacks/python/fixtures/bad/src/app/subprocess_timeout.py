# expect: pattern subprocess-needs-timeout
import subprocess


def ls() -> None:
    subprocess.run(["/bin/ls"], check=True)
