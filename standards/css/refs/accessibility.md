---
last_reviewed: 2026-12-16
---

# Accessibility

Recipes behind the accessibility floor in `SKILL.md`. Semantics and ARIA live in the framework shelves.

## Major — Focus and motion recipes

```css
:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
@media (prefers-reduced-motion: no-preference) {
  .reveal { transition: transform 300ms ease, opacity 300ms ease; }
  @view-transition { navigation: auto; }
}
```

- **Draw the focus indicator with `outline`, not `border` or `box-shadow` alone.** `outline` honours `outline-offset` and does not shift layout; with a `box-shadow` ring, keep a transparent `outline` too, because forced-colors mode removes shadows. Meet 3:1 contrast against adjacent colours (WCAG 1.4.11, AA); a 2px ring of minimum area (2.4.13 Focus Appearance, AAA) is the stronger target.
- **Gate each animation, not the whole page.** A short opacity fade may stay; spinning, zooming, parallax and auto-playing motion must stop, and state-change feedback must stay visible.

## Major — Forced colours, target size and hidden content

- **In `@media (forced-colors: active)`, use system colour keywords** (`ButtonText`, `Canvas`, `LinkText`, `Highlight`). UI drawn only with `background-image` or `box-shadow` (icon-only buttons, custom checkboxes) vanishes there, so give it a `border`, an `outline` or a real glyph.
- **Make every control at least 24×24 CSS px (WCAG 2.5.8, AA), or expand its hit area** with a positioned `::after` (`inset: -8px`); 44×44 is the stronger touch target.
- **Hide content with the technique that matches the intent.** `display: none`, `visibility: hidden` and the `hidden` attribute hide it from everyone, screen readers included. Use `.sr-only` for text that must still be announced (labels, skip links), and never `display: none` where an `.sr-only` label was meant.

```css
.sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
```
