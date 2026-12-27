<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# bash Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **bash** | `**/*.sh`, `**/*.bash`, `**/*.bats`, `.husky/*` | shell script, shell scripts, bash script, bash scripts, shellcheck, shfmt, bats-core, shebang, pipefail, posix shell |
| bash → portability ref | `content:#!/bin/sh`, `content:#!/usr/bin/env sh`, `content:#!/bin/dash`, `content:sed -i`, `content:date -d`, `content:stat -c`, `content:grep -P`, `content:readarray`, `content:mapfile`, `content:declare -A`, `content:flock` | posix, posix shell, alpine, busybox, dash, debian, macos, portable, cross-platform, bash 3.2 |

> The vocabulary tag is `shell-script`, never `bash` or `shell`: a tag's own name matches, and "run this in bash" or "app shell" is not a scripting task. For the same reason, never add `script`, `hook` or `bats` as keywords.
> Load `<SKILLS>/bash/SKILL.md` for a shell script. Many have no extension, so `cook_route.is_shell_file` reads the first line, and it leaves out zsh. Its `content:` signals are matched only in shell files (`SHELL_EXTS`).
> Load `<SKILLS>/bash/refs/portability.md` for an `sh` script, or a script that uses something Mac and Linux do differently.
