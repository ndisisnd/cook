---
last_reviewed: 2026-12-27
---

# CI/CD

Vendor-neutral pipeline rules. Flutter packaging lives in `flutter/refs/cicd.md`; Next.js build and Docker output in `nextjs/refs/tooling.md`.

## Tools first

On GitHub Actions, run `zizmor` (dangerous triggers, unpinned actions, excessive permissions, template injection) and `actionlint` with ShellCheck installed (without it, `run:` scripts go unchecked and nothing says so). Lint Dockerfiles with `hadolint`; fix what they report.

## Critical — Triggers and secrets

- **CI runs on every PR and on protected-branch merges; deploy jobs never run unreviewed PR code while holding production secrets.** Never write a `pull_request_target` job that checks out the PR head and exposes secrets.
- **Secrets are injected from the platform or a vault — never committed, baked into images, or echoed in logs** (no `printenv` or `env` dump step).

## Major — Supply chain and containers

- **Install a release-age cooldown and disable dependency lifecycle scripts by default.** Cooldown: pnpm `minimumReleaseAge` (minutes, 1440 is one day), npm `min-release-age` (days, npm 11.10+), Yarn `npmMinimalAgeGate` (a duration such as `"1w"`); exempt urgent security fixes by name. Review every new dependency, and pin CI actions to a full commit SHA, not a tag. Scripts off: npm `ignore-scripts=true`, Yarn `enableScripts: false`; pnpm already blocks them, so allow-list only the packages that need a build.
- **Publish packages through trusted publishing (OIDC, npm 11.5.1+) bound to one repo and workflow file, and set publish access to "require 2FA and disallow tokens".** After a compromise, rotate every secret reachable from developer machines and CI.
- **Container images pin the base by tag and digest, run as a non-root `USER`, and keep secrets out of layers (BuildKit secret mounts).** Never mount `/var/run/docker.sock` or run `--privileged`; drop capabilities (`--cap-drop=ALL`, `no-new-privileges`) and use a read-only root filesystem.

## Major — Release

- **Production promotes a previously built artifact; it does not rebuild from a different source state at deploy time.**
- **Stage through environments with health checks and an automatic rollback or a manual halt** before production.
