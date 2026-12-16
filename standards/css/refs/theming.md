---
last_reviewed: 2026-12-16
---

# Theming

Tokens, dark mode, colour syntax and `@property`. The theme-before-first-paint rule is in `SKILL.md`.

## Major — Tokens and dark mode

- **Components use semantic tokens (`--color-accent`), never primitives (`--blue-500`)**, so a rebrand touches one layer instead of becoming a find-and-replace.
- **Redefine the semantic tokens for dark mode rather than restyling every component** or duplicating a dark stylesheet; `light-dark(light, dark)` sets both values in one declaration. In Tailwind, defining light and dark token values once keeps `dark:` variants few.
- **Give `var()` a fallback when the property may be undefined**: `color: var(--text, black)`.
- **Register a custom property with `@property` before animating it.** An unregistered custom property is a string, so the animation silently does nothing.

## Major — Colour syntax and guards

- **Feature-gate Newly Available colour functions with `@supports`, keeping a working value outside it**, and never guard Widely Available ones (`light-dark()`, `color-mix()`, `oklch()`), where the guard is dead code. A second declaration of a custom property is not a fallback, because any value parses:

```css
:root { --accent-muted: color-mix(in oklch, var(--color-accent) 50%, transparent); }
@supports (color: oklch(from red l c h)) { :root { --accent-muted: oklch(from var(--color-accent) l c h / 0.5); } }
```

- **Use modern colour syntax in new code**: `rgb(0 0 0 / 0.5)`, not legacy `rgba(0, 0, 0, 0.5)` or `hsla()`, and no hard-coded hex outside the token layer.
