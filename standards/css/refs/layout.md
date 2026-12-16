---
last_reviewed: 2026-12-17
---

# Layout and modern features

Baseline fallbacks, container queries, viewport units and logical sizes. Overflow, `svh` and reserved-space rules are in `SKILL.md`.

## Major — Baseline fallbacks

- **A harmless fallback means the page still works without the feature**: an anchored popup falls back to fixed placement, a scroll animation to static content. Add an `@supports` gate only when absence would break layout; unsupported `text-wrap` values and `@view-transition` are ignored and need no guard.
- **When the fallback is harmless, silence the Baseline lint on that one line and give the reason** (`/* stylelint-disable-next-line plugin/use-baseline -- falls back to fixed placement */`).

## Major — Responsive layout

- **Use container queries for component responsiveness.** `container-type: inline-size` queries width, `size` queries both axes (and needs a definite size), and container units (`cqi`, `cqw`, `cqb`) size relative to the container. Keep viewport media queries for viewport-level concerns: the page shell and the global type scale.
- **Use `dvh` only where a live resize is wanted.** `lvh` is the viewport with the browser toolbar hidden and `dvh` follows the toolbar as it shows and hides, so `dvh` suits a sheet that must match the visible area; `svh` stays the default for full-height sections.
- **Write `inline-size` and `block-size` instead of `width` and `height` in new code** so layouts work right-to-left and in vertical writing; the kit rejects the other physical properties but not these two.
