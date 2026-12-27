---
last_reviewed: 2026-12-27
---
# Portability: Mac, Linux and sh

Read this for an `sh` script, for Alpine or Debian images, and for any script that must run on both Mac and Linux.

## Critical — Know what runs the script

- **Test with the shell that will run it.** On a Mac, `sh` is Bash 3.2, so Bash-only code in an `sh` script passes there and fails on Debian. Macs also have `/bin/dash`, which is close to Debian's `sh`.

| Place | Shell |
|---|---|
| macOS | Bash 3.2 |
| GitHub `ubuntu-latest`, Debian, Ubuntu | Bash 5; `sh` is dash |
| Alpine | BusyBox `sh`, no Bash unless installed |
| GitHub `run:` step | `bash -e` without `pipefail`; `shell: bash` adds it |
| Dockerfile `RUN` | `/bin/sh -c`, no `-e` |
| Makefile | `/bin/sh`, a new shell for each line |

- **In `sh`, never write `cmd &>file`.** It runs `cmd` in the background and redirects nothing, with no error. Write `cmd >file 2>&1`.
- **Never use `declare -A` where Bash 3.2 may run it.** It prints an error, and the script carries on with wrong data.

## Major — Features to avoid

- **For Bash 3.2, avoid** `mapfile`, `readarray`, `declare -A`, `${x,,}`, `|&`, `&>>`, `**`, `[[ -v x ]]`, `local -n`, `wait -n`, `${a[-1]}`, `${x@Q}`, `$EPOCHSECONDS` and `shopt -s inherit_errexit`.
- **Do not rely on a failed `[[ ]]` or `(( ))` to stop the script.** It does so from Bash 4.1, not in 3.2, so a Mac and CI behave differently.
- **For `sh`, avoid** `[[ ]]`, `==`, arrays, `<( )`, `<<<`, `function`, `source`, `${x//a/b}`, `{1..3}`, `echo -e` and `read -d`. Use `[ a = b ]`, `.`, `printf` and `set -- …` for a list.
- **Do not use `set -o pipefail` in `sh`.** It is in the 2024 standard, but Debian's dash 0.5.12 stops on it. Save output to a file and check each command.

## Major — Commands that differ

- **Replace commands that behave differently on Mac and Linux.**

| Instead of | Write |
|---|---|
| `sed -i 's/a/b/' f` | `sed -i.bak 's/a/b/' f && rm -- f.bak` |
| `mktemp x.XXXXXX.json` | `mktemp -d`, then name files inside it |
| `find -name x` | `find . -name x` |
| `which tool` | `command -v tool` |
| `date -d`, `stat -c`, `grep -P`, `head -n -1` | another tool the script already needs, or one branch per system |

- **Check for `timeout`, `flock`, `tac` and `nproc` with `command -v` first.** macOS does not have them.
