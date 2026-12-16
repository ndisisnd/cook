---
last_reviewed: 2026-12-16
---

# Styling And Optimization

Next.js placement rules for CSS, fonts, images, metadata and bundle size. General CSS and Tailwind rules live in `standards/css/`.

## Major — CSS, fonts and metadata

- **Import CSS (`import './styles.css'`) or use CSS Modules; never add manual `<link>` tags.** Do not load polyfill.io-style polyfills.
- **Use `next/font` (`next/font/google` or `next/font/local`) instead of `<link>` tags.** It self-hosts the font and removes layout shift. Apply the returned `className` or CSS `variable` on `<html>` or `<body>` in the root layout, and set `subsets`.
- **Use the metadata API (`metadata`, `generateMetadata`), not `_document.tsx` or manual `<head>` tags.** `params` is a `Promise` in 16.
- **Keep heavy libraries out of Client Components.** Load large non-initial UI with `next/dynamic` or `React.lazy` inside `<Suspense>`.

## Major — images

- **Use `next/image`, never raw `<img>`.** Set `width` and `height`, or `fill` with a sized parent, and set `sizes` for responsive images. `next/legacy/image` is deprecated.
- **Above-the-fold images use `preload` (new in 16; `priority` is deprecated)**, or `loading="eager"` with `fetchPriority="high"`.
- **Allow remote hosts with `images.remotePatterns` (protocol, hostname, pathname).** `images.domains` is deprecated.
- **Next.js 16 changed the image defaults; configure them when you need the old behaviour.** `images.qualities` defaults to `[75]`, so add every `quality` value you use.
- **Keep `images.dangerouslyAllowLocalIP` at its default `false`.** Enable it only on private networks; it carries SSRF risk.
