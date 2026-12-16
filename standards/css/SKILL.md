---
name: css
description: Pragmatic, battle-tested CSS conventions. Use when authoring or reviewing styles — a small set of durable principles (keep specificity low, scope by default, tokenize, respect the user) plus a minimal accessibility/security floor. CSS is forgiving, so this favours judgment and consistency over rigid rules; depth (layout, theming, performance, Tailwind, tooling) lives in refs.
metadata:
  targets: "Baseline Widely Available (web-features 3.50, Dec 2026) · Tailwind CSS 4.3 · WCAG 2.2 AA · Stylelint 18"
  last_reviewed: 2026-12-17
  triggers:
    files:
      - '**/*.css'
      - '**/*.scss'
      - '**/*.sass'
      - '**/*.less'
      - '**/*.pcss'
      - '**/*.postcss'
      - '**/*.module.css'
      - '**/*.module.scss'
    keywords:
      - stylesheet
      - cascade
      - specificity
      - '@layer'
      - cascade layer
      - flexbox
      - grid
      - container query
      - media query
      - custom property
      - css variable
      - design token
      - dark mode
      - clamp
      - logical property
      - z-index
      - keyframes
      - transition
      - focus-visible
      - prefers-reduced-motion
      - tailwind
      - '@apply'
      - utility class
      - sass
      - scss
      - postcss
---

# CSS

This shelf covers stylesheets and Tailwind class strings: the accessibility floor, the cascade, tokens, layout and CSS security. Markup and ARIA live in the framework shelves. Target: Baseline Widely Available (web-features 3.50, Dec 2026) and Tailwind CSS v4; a v3 project keeps v3 conventions. Match what the codebase already does; propose a methodology or tooling change (BEM to utilities, adding Tailwind or Sass) as its own task, never inside a feature change.

## Tools first

Run Stylelint and Sass with the CSS kit, `eslint-plugin-better-tailwindcss` on Tailwind class strings, and axe (`@axe-core/playwright`) on rendered pages; fix everything they report before reading on. The kit checks Baseline tiers, colour syntax, selectors, breakpoint units and physical properties. The tools miss Tailwind focus and motion classes and reflow, so the rules below still apply. Setup: `refs/tooling.md`.

## Critical — Accessibility floor

- **Keep focus visible.** Never ship `outline: none` (or `0`), or Tailwind `outline-none`, without a visible `:focus-visible` replacement; in Tailwind use `focus-visible:`, not bare `focus:`. The ring needs 3:1 contrast against the colours next to it (WCAG 1.4.11). Recipe: `refs/accessibility.md`.
- **Never disable zoom or break reflow.** Never set `user-scalable=no`, or `maximum-scale` below 2, in the viewport meta tag. Content must reflow with no horizontal scroll at 320 CSS px and stay usable at 400% zoom, so size text in `rem` and give every fluid `clamp()` a viewport term and a `rem` floor.
- **Meet contrast and never convey meaning by colour alone.** Body text needs 4.5:1, and large text, icons and control borders 3:1, measured on the colour actually rendered (after `opacity`). Status, errors, required fields and risk flags also need text, an icon or a shape (WCAG 1.4.1).
- **Gate motion behind the user's preference.** Wrap each non-essential animation, `scroll-behavior: smooth`, view transition and scroll-driven animation in `@media (prefers-reduced-motion: no-preference)` (`motion-safe:` in Tailwind). An animation that runs forever also needs a pause control (WCAG 2.2.2, Level A). Never use a global `0.01ms` reset instead: it also removes the transitions that show a state change.

## Critical — Untrusted input and generated classes

- **Never put untrusted input into CSS**: not into `url()`, `content`, a custom-property value, a `style` string or an injected `<style>` block. If a user supplies a value (a brand colour, a logo), validate it against an allowlist first (a parsed colour, a number range, an `https:` URL on a known host) and set it as one custom property, never by string concatenation. Injected CSS can read attribute values and send them out through `url()`. Depth: `refs/security.md`.
- **Never build Tailwind class names from string pieces** (`` `bg-${tone}-500` ``, `"text-" + size`). Tailwind only generates classes it finds as whole strings in source, so the style silently disappears in production. Map each variant to a complete class string (`{ danger: "bg-red-500" }`).

## Major — Cascade, scope and tokens

- **Keep specificity low and flat.** Style with a single class, keep selectors at most 3 levels deep, and avoid `!important`. When order matters, use `@layer` rather than heavier selectors, and wrap reset and base rules in `:where()` so their specificity is zero and component authors never have to out-specify them. Depth: `refs/architecture.md`.
- **Scope by default** with CSS Modules, BEM or utilities, and keep bare element selectors to reset and base styles. Use `@scope` only as progressive enhancement over class-based scoping that already works.
- **Tokenize; don't hardcode.** Keep one source of truth for colour, spacing and type (never redefine the same token in multiple files), use custom properties for anything themeable, and take values from a scale, not magic numbers. Use a small named `z-index` scale, never `z-index: 9999` escalation. Depth: `refs/theming.md`.
- **Use the platform and Baseline.** Set `browserslist` to `baseline widely available`; native nesting, custom properties, `clamp()` and `color-mix()` replace most preprocessor use. Use a feature newer than Widely Available only with a harmless fallback, and gate Limited features with `@supports`. Fallbacks: `refs/layout.md`.

## Major — Layout, motion and theme

- **Animate only `transform` and `opacity`.** Never animate `width`, `height`, `top`, `left` or `margin`, which re-lay out the page every frame, and never write `transition: all`; name the properties.
- **Use `svh` (or `dvh`) for full-height sections, not `100vh`**, which on mobile is the height with the browser toolbar hidden, so the bottom is clipped.
- **Stop flex and grid overflow.** Give flex or grid children with long content `min-width: 0`, write auto-fill tracks as `minmax(min(16rem, 100%), 1fr)`, and never set fixed pixel heights on containers with variable content.
- **Reserve space for media, embeds and fonts.** Put `aspect-ratio` and `object-fit` on the image or video element itself, not only its wrapper, and a `min-height` on async content slots (ads, embeds), so nothing causes cumulative layout shift. Load web fonts with `font-display: swap` or `optional` and a metric-matched fallback, so text is never invisible and does not jump. Depth: `refs/performance.md`.
- **Apply the theme before first paint and declare `color-scheme`.** Set the stored theme in an inline script or on the server, not after hydration; set `color-scheme` (and `<meta name="color-scheme" content="light dark">`) so form controls and scrollbars follow it; and keep a "follow the system" option. Depth: `refs/theming.md`.
- **Use `<dialog>` or the `popover` attribute (Newly Available) for overlays**, not a hand-built `position: fixed` `div`, so focus, Escape and the top layer work. Animate entry with `@starting-style`, gated as above.
