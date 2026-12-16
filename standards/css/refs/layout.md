---
last_reviewed: 2026-12-16
---

# Layout and modern features

Container queries, logical properties, viewport units, breakpoints and Baseline tiers. Overflow, `svh` and reserved-space rules are in `SKILL.md`.

## Major — Baseline status (web-features 3.50, Dec 2026)

The Baseline lint (`refs/tooling.md`) replaces this list once it ships in the stack kit.

- **Widely Available — use freely, no guard:** `:has()`, native nesting, subgrid, container size queries, `@layer`, `<dialog>`, `color-mix()`, `oklch()`, `svh`/`lvh`/`dvh` (since 2025-06-05), `light-dark()` and `text-wrap: balance` (since 2026-11-13).
- **Newly Available — use with a harmless fallback:** `popover` (since 2025-01-27), `@starting-style`, `font-size-adjust`, `content-visibility` (since 2025-09-15), same-document view transitions (since 2025-10-14), scroll-driven animations (since 2026-10-27), cross-document view transitions (`@view-transition`) and anchor positioning (both since 2026-12-08), container style queries, `@scope` (Widely from 2028-09-24), `@property` (Widely about 2027-01) and relative colour syntax (Widely about 2027-03).
- **Limited — gate with `@supports` and keep a working fallback:** `text-wrap: pretty`. Tiers move, so re-check webstatus.dev or the `web-features` package before relying on a tier listed here.
- **A harmless fallback means the page still works without the feature**: an anchored popup falls back to fixed placement, a scroll animation to static content. Add an `@supports` gate only when absence would break layout; unsupported `text-wrap` values and `@view-transition` are ignored and need no guard.

## Major — Responsive layout

- **Use container queries for component responsiveness.** `container-type: inline-size` queries width, `size` queries both axes (and needs a definite size), and container units (`cqi`, `cqw`, `cqb`) size relative to the container. Keep viewport media queries for viewport-level concerns: the page shell and the global type scale.
- **Write breakpoints in `rem`** (`@media (min-width: 48rem)`) so they respond to the user's font size.
- **Use `dvh` only where a live resize is wanted.** `lvh` is the viewport with the browser toolbar hidden and `dvh` follows the toolbar as it shows and hides, so `dvh` suits a sheet that must match the visible area; `svh` stays the default for full-height sections.
- **Write logical properties in new code** so layouts work right-to-left and in vertical writing: `margin-inline-start` / `margin-inline-end` for `margin-left` / `margin-right`, `margin-block-start` / `margin-block-end` for `margin-top` / `margin-bottom`, `inline-size` / `block-size` for `width` / `height`, `inset-inline-start` / `inset-block-start` for `left` / `top` inset, `text-align: start` for `text-align: left`, and `border-start-start-radius` for `border-top-left-radius`.
