---
last_reviewed: 2026-12-16
---

# Performance

Fonts, the render-blocking path and `will-change`. Compositor-only animation and reserved space are in `SKILL.md`.

## Major — Fonts and delivery

```css
@font-face { font-family: "Inter"; src: url("/fonts/inter.woff2") format("woff2"); font-display: swap; }
@font-face { font-family: "Inter Fallback"; src: local("Arial"); size-adjust: 107%; ascent-override: 90%; descent-override: 22%; }
:root { --font-sans: "Inter", "Inter Fallback", sans-serif; }
```

- **Build the swap-shift fix as a separate fallback `@font-face`** whose `size-adjust`, `ascent-override` and `descent-override` are tuned to the web font (above), or match x-heights with `font-size-adjust` (Newly Available). `next/font` and Fontaine generate the fallback for you.
- **Preload the critical font** (`<link rel="preload" as="font" type="font/woff2" crossorigin>`) and self-host it as `woff2`.
- **Keep the render-blocking path small.** CSS blocks rendering, so inline the critical above-the-fold CSS in `<head>`, load the rest without blocking, and scope non-critical stylesheets with a `media` attribute (`media="print"`, `media="(min-width: 60rem)"`).
- **Apply `will-change` just before an animation and remove it after.** A permanently promoted element wastes GPU memory, and promoting many elements is slower than promoting none.
