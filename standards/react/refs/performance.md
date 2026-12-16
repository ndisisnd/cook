---
last_reviewed: 2026-12-16
---
# React Performance

Depth for slow pages and re-render work. Parallel fetching, memoization and barrel files live in `SKILL.md`.

## Major — loading and rendering

- **Start fetches before render**, in route loaders or event handlers, not in effects after mount.
- **Wrap slow subtrees in `<Suspense fallback={...}>`** so the rest of the page renders first.
- **Lazy-load heavy, non-initial components** with `const Chart = lazy(() => import('./Chart'))` inside `<Suspense>`.
- **The React Compiler skips components that break the Rules of React** (mutating props or state, reading `ref.current` in render). Fix the violation that `eslint-plugin-react-hooks` reports instead of adding memoization.
- **Virtualize lists of roughly 500 or more rows** with `@tanstack/react-virtual`.
- **Use CSS `content-visibility: auto` with `contain-intrinsic-size`** to skip layout and paint for large off-screen sections.
