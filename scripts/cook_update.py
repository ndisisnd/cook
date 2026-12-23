#!/usr/bin/env python3
"""Update the installed cook skill itself (`/cook --update`, v1.15.4).

    python3 scripts/cook_update.py            # update this copy of cook
    python3 scripts/cook_update.py --check    # say what would change, change nothing
    python3 scripts/cook_update.py --from DIR # use a local cook clone (no network)

Not to be confused with `cook_stack.py update`, which updates the checking tools
cook set up inside one project.

Downloads the published `main` tarball, compares it with this copy, then runs the
downloaded `install.sh`, so the new version's own file lists decide what is copied
and which retired files are removed. The cache and the usage log are not touched.
Files are compared as well as versions, because a fix can land on `main` between
two version numbers. Stdlib only; avoids `tomllib` so an old python3 can still update.

Exit codes: 0 updated, up to date or checked; 1 error.
"""
from __future__ import annotations

import argparse
import filecmp
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DEST = Path(__file__).resolve().parent.parent
TARBALL = "https://codeload.github.com/ndisisnd/cook/tar.gz/refs/heads/main"
NOTES_URL = "https://github.com/ndisisnd/cook/blob/main/RELEASES.md"
MAX_NOTES = 5


class UpdateError(Exception):
    pass


def version_of(root: Path) -> str | None:
    """COOK_VERSION read as text; None for a copy older than v1.7.0."""
    try:
        text = (root / "scripts" / "cook_stack.py").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r'^COOK_VERSION = "(\d+(?:\.\d+)*)"', text, re.M)
    return m[1] if m else None


def as_tuple(version: str | None) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split(".")) if version else ()


def shell_list(root: Path, name: str) -> list[str]:
    """The entries of a `NAME=( ... )` block in root/install.sh."""
    try:
        text = (root / "install.sh").read_text(encoding="utf-8")
    except OSError:
        raise UpdateError(f"no install.sh in {root}")
    m = re.search(rf"^{name}=\(\n(.*?)^\)", text, re.M | re.S)
    return m[1].split() if m else []


def compare(new: Path, dest: Path) -> dict[str, list[str]]:
    files = shell_list(new, "FILES")
    missing = [f for f in files if not (new / f).is_file()]
    if not files or missing:
        raise UpdateError("the new version is incomplete"
                          + (f" (missing {', '.join(missing[:5])})" if missing else "")
                          + "; nothing was changed")
    return {
        "added": [f for f in files if not (dest / f).exists()],
        "changed": [f for f in files if (dest / f).exists()
                    and not filecmp.cmp(new / f, dest / f, shallow=False)],
        "retired": [f for f in shell_list(new, "RETIRED") if (dest / f).is_file()],
    }


def release_notes(new: Path, current: str | None) -> list[str]:
    """`vX.Y.Z  summary` for each release newer than `current`, newest first."""
    try:
        text = (new / "RELEASES.md").read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for m in re.finditer(r"^## v(\d+(?:\.\d+)*)[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S):
        if as_tuple(m[1]) > as_tuple(current):
            quote = re.search(r"^> *(.+)$", m[2], re.M)
            out.append(f"v{m[1]}  {quote[1] if quote else ''}".rstrip())
    return out


def download(tmp: Path) -> Path:
    tgz, src = tmp / "cook.tar.gz", tmp / "src"
    src.mkdir()
    for cmd, problem in (
        (["curl", "-fsSL", "--retry", "3", "--retry-delay", "2", "--connect-timeout", "10",
          TARBALL, "-o", str(tgz)], "download failed; check your connection"),
        (["tar", "-xzf", str(tgz), "-C", str(src), "--strip-components=1"],
         "could not unpack the download"),
    ):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except FileNotFoundError:
            raise UpdateError(f"{cmd[0]} is required but not found")
        except subprocess.TimeoutExpired:
            raise UpdateError(f"{problem} (timed out); nothing was changed")
        if r.returncode:
            raise UpdateError(f"{problem}; nothing was changed\n{r.stderr.strip()}".rstrip())
    return src


def install(new: Path, dest: Path) -> None:
    env = {**os.environ, "COOK_SRC": str(new), "COOK_DIR": str(dest)}
    r = subprocess.run(["bash", str(new / "install.sh")], env=env, capture_output=True, text=True)
    if r.returncode or any(compare(new, dest).values()):
        raise UpdateError("the update did not finish; run it again\n" + r.stderr.strip()[-1500:])


def run(new: Path, dest: Path, check: bool) -> None:
    current, latest = version_of(dest), version_of(new)
    if not latest:
        raise UpdateError("could not read the new version number; nothing was changed")
    have = f"v{current}" if current else "an older version"
    if as_tuple(current) > as_tuple(latest):
        print(f"cook {have} is newer than the published v{latest}. Nothing to do.")
        return
    diff = compare(new, dest)
    if not any(diff.values()):
        print(f"cook is up to date (v{latest}).")
        return

    if current == latest:
        print(f"cook v{latest}: same version, but some files differ from the published ones.")
    else:
        print(f"cook {have} -> v{latest}")
    notes = release_notes(new, current)
    if notes:
        print("\nWhat's new:")
        for line in notes[:MAX_NOTES]:
            print(f"  {line}")
        if len(notes) > MAX_NOTES:
            print(f"  ...and {len(notes) - MAX_NOTES} earlier releases")
        print(f"  Full notes: {NOTES_URL}")
    print(f"\nFiles: {len(diff['added'])} new, {len(diff['changed'])} changed, "
          f"{len(diff['retired'])} retired (removed)")
    if check:
        print("\nNothing was changed. Run `/cook --update` to install it.")
        return
    install(new, dest)
    print(f"\nUpdated {dest} to v{latest}.")
    print("Projects set up with cook keep their own tools. To check one, run in it:\n"
          f"  python3 {dest}/scripts/cook_stack.py status")


def main() -> int:
    ap = argparse.ArgumentParser(description="update the installed cook skill")
    ap.add_argument("--check", action="store_true", help="only say what would change")
    ap.add_argument("--from", dest="source", type=Path, metavar="DIR",
                    help="a local cook clone to update from, instead of downloading")
    args = ap.parse_args()
    try:
        if (DEST / ".git").exists():
            raise UpdateError(f"{DEST} is a git clone; update it with `git pull`")
        if args.source:
            run(args.source.expanduser().resolve(), DEST, args.check)
        else:
            with tempfile.TemporaryDirectory(prefix="cook-update.") as tmp:
                run(download(Path(tmp)), DEST, args.check)
    except (UpdateError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
