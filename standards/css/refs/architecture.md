---
last_reviewed: 2026-12-16
---

# Architecture

Cascade layers and selector strategy; the one-line specificity rule is in `SKILL.md`.

## Major — Cascade layers and selectors

```css
@layer reset, third-party, base, components, utilities;   /* entry.css only */
@import "vendor-widget.css" layer(third-party);
```

- **Declare the layer order once, in the single entry file that imports the rest in layer order**, rather than relying on source order across files. A later layer beats an earlier one regardless of specificity, so a one-class `.mt-0` in `utilities` beats `.card` in `components` with no `!important`.
- **Remember that unlayered styles beat every layer.** Keep almost everything layered; leave only deliberate overrides unlayered.
- **Put third-party CSS in its own early layer** so your own styles win without `!important`.
- **Target classes; avoid IDs and over-qualified selectors** such as `div.card` (write `.card`). Deep chains such as `.a .b .c .d` are brittle and hard to override.
