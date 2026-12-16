# /// script
# requires-python = ">=3.14"
# dependencies = []
# [tool.uv]
# exclude-newer = "2026-12-01T00:00:00Z"
# ///
"""Write a one-line report atomically. Re-running skips finished work."""

import logging
import os
import sys
import tempfile
from pathlib import Path

log = logging.getLogger(__name__)


def write_atomic(target: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=target.parent, delete=False
    ) as tmp:
        tmp.write(text)
        tmp.flush()
        os.fsync(tmp.fileno())
    Path(tmp.name).replace(target)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    target = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "report.txt"
    )
    if target.exists():
        log.info("already written: %s", target)
        return 0
    write_atomic(target, "ok\n")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
