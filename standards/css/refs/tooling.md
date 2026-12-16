---
last_reviewed: 2026-12-16
---

# Tooling

Setup for the checks named in `SKILL.md`, the build pipeline and Sass.

## Major — The check kit

```jsonc
// .stylelintrc.json (Stylelint 18)
{
  "extends": ["stylelint-config-standard"],
  "plugins": ["@double-great/stylelint-a11y", "stylelint-plugin-use-baseline"],
  "rules": {
    "a11y/no-outline-none": true,
    "a11y/media-prefers-reduced-motion": true,
    "plugin/use-baseline": [true, { "available": "widely", "severity": "warning" }],
    "selector-max-id": 0,
    "selector-no-qualifying-type": true,
    "selector-max-specificity": "0,4,1",
    "selector-max-compound-selectors": 3,
    "declaration-no-important": [true, { "severity": "warning" }],
    "declaration-property-value-disallowed-list": { "transition": ["/\\ball\\b/"] }
  },
  "overrides": [{ "files": ["**/reset.css", "**/base.css"], "rules": { "selector-max-specificity": null } }]
}
```

- **Run Stylelint in CI and pre-commit with this config.** `stylelint-config-standard` already rejects vendor prefixes and legacy colour notation. The `,1` in `selector-max-specificity` is deliberate: element selectors in reset and base (`0,0,1`) would fail a `0,x,0` cap, and those files are also exempted through `overrides`.
- **Drive prefixing and lowering from one `browserslist`** (`"baseline widely available"`) through Lightning CSS or PostCSS, and never hand-write vendor prefixes. Widen it (`baseline widely available with downstream`) only for a known audience need.
- **For Tailwind, enable `eslint-plugin-better-tailwindcss`** with at least `no-concatenated-classes`, `no-conflicting-classes`, `enforce-canonical-classes` and `enforce-consistent-class-order`; Stylelint never sees class strings.
- **Run axe (`@axe-core/playwright`) on rendered pages** for contrast, a zoom-blocking viewport meta tag and target size, plus a Playwright check at a 320px viewport for reflow.

## Major — Sass and nesting

- **In Sass, use `@use` / `@forward`, never the deprecated `@import`, and `math.div()` instead of `/` division.** Build with `sass --fatal-deprecation=import,slash-div` and run the Sass migrator on legacy `@import` code.
- **CSS nests natively (`&`, nested `@media`), so you may not need Sass; keep nesting at most 3 levels deep** in either; native nesting matches selectors slightly differently from Sass, and deep nesting inflates specificity.
