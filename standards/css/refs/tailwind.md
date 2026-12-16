---
last_reviewed: 2026-12-16
---

# Tailwind CSS

Tailwind authoring beyond the `SKILL.md` rules on string-built classes, `outline-none` and motion. Framework integration lives in `nextjs/refs/styling-and-optimization.md`.

## Major — Version and theme

- **Match the project's major version and never mix v3 and v4 paradigms.** v4 is configured in CSS (`@import "tailwindcss"`, `@theme`) and does not support Sass, Less or Stylus; v3 uses `tailwind.config.js` with complete `content` globs. v4 needs Safari 16.4, Chrome 111 and Firefox 128; stay on v3.4 if `browserslist` must support older browsers.
- **Prefer scale tokens (`p-4`, `text-lg`, `gap-6`) over arbitrary values.** Keep `w-[347px]` or `bg-[#1da1f2]` for true one-offs; when a value repeats, add it to `@theme` so it becomes a token.
- **Use `@apply` sparingly**: it rebuilds the component abstractions Tailwind exists to avoid. Keep it for markup you do not control (CMS or third-party HTML) or a tiny base primitive. In v4, a CSS Module or component `<style>` block that uses `@apply` needs `@reference "../app.css"`.
- **Write custom utilities with `@utility`** (v4) or a plugin (v3), not loose global CSS. Use logical utilities (`ms-*`, `ps-*`, `inset-s-*`); `start-*` and `end-*` are deprecated since 4.2.

## Major — Class strings

```ts
export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs)); // clsx + tailwind-merge
```

- **Merge dynamic or overridable classes with `cn()`.** Without `tailwind-merge`, a caller's `px-6` and the base `px-4` both land and stylesheet order decides which wins. Framework shelves point here for this pattern.
- **Sort classes with a tool** (`prettier-plugin-tailwindcss` or better-tailwindcss `enforce-consistent-class-order`): layout, box, typography, visual, then state and responsive.
- **Use container-query variants for component responsiveness**: `@container` on the parent and `@md:` (or `@container/sidebar` with `@md/sidebar:`) on children.
- **Fix the token or class order instead of using important utilities.** When one is unavoidable, v4 puts `!` at the end (`bg-red-500!`); the leading v3 form (`!bg-red-500`) is deprecated.
