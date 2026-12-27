---
name: bash
description: Shell script standards for Bash and POSIX sh. Use when writing or reviewing .sh, .bash or .bats files, scripts with a shell first line and no extension, Git hooks, install scripts or container entrypoints.
metadata:
  targets: "Bash 3.2+ and POSIX sh · ShellCheck 0.12 · shfmt 3.15"
  last_reviewed: 2026-12-27
  triggers:
    files:
      - '**/*.sh'
      - '**/*.bash'
      - '**/*.bats'
      - '.husky/*'
    keywords:
      - shell script
      - bash script
      - shellcheck
      - shebang
---

# Bash

This shelf covers scripts written in Bash or `sh`. Shell inside workflows and Dockerfiles belongs to `global/refs/cicd.md`. These rules do not fit zsh, which splits words and numbers arrays differently. Mac, Linux and `sh` differences are in `refs/portability.md`.

## Tools first

Run `shellcheck <file>` and fix what it reports, then `shfmt -d <file>` if the project uses shfmt. Always run `bash -n <file>` (`sh -n` for an `sh` script). If ShellCheck is not installed, say so, and check by eye that every `"$var"`, `"$@"` and `"$(cmd)"` is quoted. Silence one code on one line, with a reason: `# shellcheck disable=SC2086 # flags are a fixed list`.

## Critical — Deleting files

- **Before a recursive delete, prove that the path is inside a folder the script owns.** `${dir:?}` stops only an empty path, not `/`, `..` or a link that leads elsewhere. Resolve both paths first:

```bash
root=$(cd -- "$root" && pwd -P) || exit 1
dir=$(cd -- "${dir:?}" >/dev/null && pwd -P) || exit 1
case $dir in
  "$root"/?*) rm -rf -- "$dir" ;;
  *) echo "refusing to delete $dir" >&2; exit 1 ;;
esac
```

- **Never run a recursive delete on `$HOME`, `~`, `/` or a bare `*`.** When you run commands yourself, set, use and delete a temporary path in the same command, because a variable from an earlier command may be empty.

## Critical — Untrusted input and secrets

- **Never pass outside data to `eval`, `sh -c` or a remote `ssh` command.** Build a command as an array and run it: `cmd=(tool --name "$name"); "${cmd[@]}"`. Send data to a remote command on stdin.
- **Check that a value is a number before using it in `$(( ))` or `[[ $n -eq 0 ]]`.** Those run commands hidden in text such as `a[$(cmd)]`. Use `case $n in ''|*[!0-9]*) exit 2 ;; esac`.
- **Keep secrets out of command arguments, where other users can read them.** Use stdin or a protected file: `--password-stdin`, `curl -H @file`. Never use `set -x` where a secret is in use, because it prints the value.
- **Download to a file, check a pinned checksum or signature, then run it.** Never pipe a download into a shell. If you publish an installer that people do pipe, put all of it in `main` and call `main "$@"` on the last line, so a cut-off download runs nothing.

## Critical — Checks that must not pass by accident

- **Make a security check fail when its command fails.** `scan 2>/dev/null | grep -q bad && exit 1` passes when `scan` itself breaks. Run it first with `out=$(scan) || exit 1`, then search `$out`.

## Major — Errors

- **Start a Bash script with `set -euo pipefail`, but still check each step that matters with `if ! cmd; then`.** `set -e` is off inside any function called from `if`, `&&`, `||` or `!`. It also misses failures in `local x=$(cmd)` (declare first, assign on the next line), in `echo "$(cmd)"`, and in `< <(cmd)`.
- **Do not add `set -e`, `-u` or `pipefail` to an existing script without running it.** They change what it does.
- **Do not pipe into `grep -q` or `head` under `pipefail`.** They stop reading early, the first command is killed, and a match reads as a failure. Save the output first, then search it.
- **Handle "no match" apart from "error".** `grep` and `diff` return 1 for a normal "no" and 2 or more for a failure. Write `st=0; grep … || st=$?` and test both. `|| true` and `2>/dev/null` hide real errors.
- **Never end a function or script with `[[ test ]] && cmd`.** When the test is false, it returns a failure. Use `if`. For the same reason, count with `i=$((i + 1))`, not `((i++))`.
- **Send errors to stderr and return a non-zero status.** Print only the result on stdout.

## Major — Files, locks and background work

- **Create temporary files with `mktemp`, and set `trap 'rm -rf -- "$tmp"' EXIT` on the next line.** In an `sh` script, also add `trap 'exit 130' INT; trap 'exit 143' TERM`, because `sh` may skip the `EXIT` trap when it is stopped.
- **Replace a file in one step.** Write to `mktemp "$file.XXXXXX"` in the same folder, run `cp -p "$file" "$tmp"` first to keep its permissions, then `mv` it over the original.
- **Take a lock with one command: `mkdir "$lock"`, or `flock` on Linux.** Never test for a lock file and then create it. Say what clears a lock left by a crash.
- **Collect each background job by its ID: `cmd & pid=$!`, then `wait "$pid"`.** A plain `wait` reports success even when a job failed.
- **Make setup and deploy scripts safe to run twice.** Use `mkdir -p`, and check before you append a line.
- **Limit every network call:** `curl --fail --connect-timeout 10 --max-time 60`, with a fixed number of retries.

## Major — Correct data

- **Choose the shell first, and use only its features.** Follow the first line of the script, then what runs it. With no other evidence, write `#!/usr/bin/env bash` and stay within Bash 3.2, which Macs ship: no `mapfile`, `declare -A`, `${x,,}` or `local -n`. An `sh` script has no arrays, `[[ ]]` or `<( )`.
- **Accept any file name.** Use `./*` globs, `--` before names, and `while IFS= read -r -d '' f; do …; done < <(find . -print0)`.
- **Read a file with `while IFS= read -r line || [[ -n $line ]]`.** Without the second part, a last line with no line break is lost.
- **Guard an array that may be empty: `${a[@]+"${a[@]}"}`.** Before Bash 4.4, `"${a[@]}"` stops the script under `set -u`.
- **Write `$((10#$n))` for numbers with leading zeros.** `08` is an error and `010` is 8.
- **Print data with `printf '%s\n' "$x"`, not `echo`,** which swallows a value such as `-n`.

## Major — When to stop using shell

- **Suggest another language when a script needs nested data, more JSON than a simple `jq` call, real option parsing or tests of its logic.** Use one that the project already has. Say it once, and never rewrite a working script unasked.
