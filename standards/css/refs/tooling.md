---
last_reviewed: 2026-12-17
---

# Tooling

The CSS kit (Stylelint and Sass config), the build pipeline and Sass.

## Major — The CSS kit

Copy this as `.stylelintrc.json` and add `stylelint@^18.2.0`, `stylelint-config-standard@^41.1.0`, `@double-great/stylelint-a11y@^3.8.4`, `stylelint-plugin-use-baseline@^1.5.0` and, for Sass, `sass@^1.109.0` (versions at the time of `last_reviewed`):

```json
{
  "extends": ["stylelint-config-standard"],
  "plugins": ["@double-great/stylelint-a11y", "stylelint-plugin-use-baseline"],
  "rules": {
    "a11y/no-outline-none": true,
    "a11y/media-prefers-reduced-motion": true,
    "plugin/use-baseline": [true, { "available": "widely" }],
    "selector-max-id": 0,
    "selector-no-qualifying-type": true,
    "selector-max-specificity": "0,4,1",
    "selector-max-compound-selectors": 3,
    "declaration-no-important": [true, { "severity": "warning" }],
    "color-no-hex": true,
    "media-feature-name-unit-allowed-list": { "/width$/": ["rem", "em"] },
    "property-disallowed-list": [
      "/^(margin|padding)-(top|right|bottom|left)$/", "top", "right", "bottom", "left",
      "/^border-(top|bottom)-(left|right)-radius$/"
    ],
    "declaration-property-value-disallowed-list": {
      "transition": ["/\\ball\\b/"],
      "text-align": ["left", "right"]
    }
  },
  "overrides": [
    { "files": ["**/reset.css", "**/base.css"], "rules": { "selector-max-specificity": null } },
    { "files": ["**/tokens.css"], "rules": { "color-no-hex": null } }
  ]
}
```

- **Run `stylelint --max-warnings 0 "**/*.css"` in CI and pre-commit with this config.** `stylelint-config-standard` already rejects vendor prefixes and legacy colour notation; `plugin/use-baseline` carries the Baseline tiers, so update the plugin instead of keeping a tier list. Physical properties (`margin-left`, `top`, `text-align: left`) and hex outside `tokens.css` are rejected. The kit's proof lives in the cook repo at `kits/css/` (`node kits/css/check.mjs`). The `,1` in `selector-max-specificity` is deliberate: element selectors in reset and base (`0,0,1`) would fail a `0,x,0` cap, and those files are also exempted through `overrides`.
- **Drive prefixing and lowering from one `browserslist`** (`"baseline widely available"`) through Lightning CSS or PostCSS, and never hand-write vendor prefixes. Widen it (`baseline widely available with downstream`) only for a known audience need.
- **For Tailwind, enable `eslint-plugin-better-tailwindcss`** with at least `no-concatenated-classes`, `no-conflicting-classes`, `enforce-canonical-classes` and `enforce-consistent-class-order`; Stylelint never sees class strings.
- **Run axe (`@axe-core/playwright`) on rendered pages** for contrast, a zoom-blocking viewport meta tag and target size, plus a Playwright check at a 320px viewport for reflow.

## Major — Sass and nesting

- **Build Sass with `sass --fatal-deprecation=import,slash-div`**, which fails on `@import` (use `@use` / `@forward`) and on `/` division (use `math.div()`); run the Sass migrator (`npx sass-migrator module`) on legacy `@import` code.
- **CSS nests natively (`&`, nested `@media`), so you may not need Sass; keep nesting at most 3 levels deep** in either; native nesting matches selectors slightly differently from Sass, and deep nesting inflates specificity.
