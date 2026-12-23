---
last_reviewed: 2026-12-23
---

# Helm and Kustomize

Use this ref when writing or changing a Helm chart, a Helm command or a Kustomize overlay. Rules for the resources they produce are in `SKILL.md`.

## Critical — Changes to live releases

- **When you replace `commonLabels` on a deployed workload, keep its selectors unchanged.** `commonLabels` is deprecated and also writes into selectors, while its replacement, `labels`, does not by default. For labels that are already in live selectors, set `includeSelectors: true`; for new labels, leave it off.
- **Do not rely on Helm to upgrade CRDs.** Helm installs files in `crds/` only when the CRD is missing, and it never upgrades, deletes or templates them. Ship CRD changes as a separate step or a separate chart, and say so in the upgrade notes.

## Major — Helm

- **Quote string values in templates (`{{ .Values.name | quote }}`), and leave integers such as ports unquoted.** Environment variable values are always strings, so quote them even when they hold a number.
- **Provide a `values.schema.json` for a chart that other people install.** Helm then rejects a wrong or missing value before it reaches the cluster.
- **Match flag names to the installed Helm version.** Helm 4 renames `--atomic` to `--rollback-on-failure` and `--force` to `--force-replace`; the old names still work but print a warning. In Helm 4, `--post-renderer` takes the name of a plugin, not the path of an executable.

## Major — Kustomize

- **Use the current fields:** `resources` instead of `bases`, `patches` instead of `patchesStrategicMerge` and `patchesJson6902`, `images` instead of `imageTags`, and `replacements` instead of `vars`. Leave working files alone unless the task touches them.
