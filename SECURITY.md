# Security policy

## Reporting a vulnerability

Please don't open a public issue for a security problem. Report it privately through
[GitHub's private vulnerability reporting](https://github.com/ndisisnd/cook/security/advisories/new)
— it goes straight to the maintainer and stays closed until there's a fix.

Include what you can: what the issue is, how to reproduce it, and what an attacker
could do with it. A rough report is more useful than no report.

You'll get an acknowledgment as soon as a maintainer sees it. Once a fix ships, you'll
be credited in the advisory unless you'd rather not be.

## Supported versions

This project is distributed from `main`, with tagged releases cut from it; the newest tag
is the current release. Fixes land on `main`; there are no maintained release branches. If
you're on an older version, update with `/cook --update` (v1.15.4 or later) or re-run the
installer rather than waiting for a backport.

## Scope

cook runs locally inside Claude Code. What it touches depends on what you ask it to do:

- **A normal run** reads your repository (file paths, manifests, git context) and compiles
  standards from its own bundled `standards/` library into a markdown payload. It does not
  change your code.
- **Installing and updating** (`install.sh`, `/cook --update`) fetch a tarball of `main` from
  GitHub over HTTPS. They write only inside the install directory, `~/.claude/skills/cook/`
  (or the path you set with `COOK_DIR`), and remove files cook no longer ships. An update
  runs the `install.sh` it downloaded.
- **Project setup** (`/cook --setup`) runs the project's own check commands once to see
  whether they work, even in the dry run. After you approve the plan, it can change files in
  the project, add hooks to `.claude/settings.json` and install packages with your package
  manager.
- **The hooks setup adds** run the project's checks after edits and at the end of a turn.

There is no server, no network listener, and no credential handling. Optional telemetry is
written to a local, gitignored JSON store and is off by default. The realistic surface is
what gets downloaded and unpacked, the project commands that setup and the hooks run, and
the files cook reads and writes.

## Disclosure

Report privately, and please hold off on publishing until a fix is out. Fixed issues are
published as a GitHub advisory with credit to the reporter.
