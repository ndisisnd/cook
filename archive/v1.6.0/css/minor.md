# css: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 10.

## `standards/css/refs/accessibility.md`

- Only use `forced-color-adjust: none` when you *must* preserve specific colours (e.g. a colour picker swatch), and then restore visibility manually.  <!-- L63 -->

## `standards/css/refs/architecture.md`

- Use `:is()` / `:where()` to flatten grouped selectors. Remember: `:is()` takes the **highest** specificity of its arguments; `:where()` is always **zero**.  <!-- L76 -->

## `standards/css/refs/performance.md`

- Never blanket `will-change: transform` on many elements; too many layers is slower than none.  <!-- L29 -->
- Prefer `transform`-based reveal animations over height/margin animations for accordions (or animate to `height: auto` via modern `interpolate-size: allow-keywords` / `calc-size()` where supported, with a reduced-motion guard).  <!-- L96 -->
- No `content-visibility`/`contain` on long, independent sections.  <!-- L102 -->

## `standards/css/refs/tailwind.md`

- Group/peer state: `group-hover:`, `peer-checked:`, `has-[...]:`, `data-[state=open]:` — prefer these declarative variants over JS class toggling.  <!-- L130 -->
- Incomplete v3 `content` globs → classes silently dropped.  <!-- L142 -->

## `standards/css/refs/theming.md`

- Prefer **`oklch()`** (Widely Available; perceptually uniform: equal lightness steps look equal; predictable for generating scales and accessible contrast). `hsl()` is fine but non-uniform.  <!-- L72 -->

## `standards/css/refs/tooling.md`

- **PostCSS** (`autoprefixer` + `postcss-preset-env`) or **Lightning CSS** (Rust, used by Vite/Parcel; prefixing, minification, lowering in one pass). Prefer Lightning CSS in new Vite/Bun setups.  <!-- L28 -->
- Avoid the `&__element` BEM-via-nesting trap; it hides real specificity.  <!-- L40 -->
