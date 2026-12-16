---
last_reviewed: 2026-12-17
---

# App Router

Depth for routes, error handling, Route Handlers, runtime choice and self-hosting. Async route API and `redirect()` rules live in `SKILL.md`; `next build` checks `default.tsx`.

## Major — file conventions and errors

- **`error.tsx` and `global-error.tsx` must be Client Components.** `global-error.tsx` replaces the root layout and renders its own `<html>` and `<body>`. For a component-level boundary inside the App Router, use `catchError` from `next/error` (stable since 16.3) instead of a plain React boundary, because it lets `redirect()` and `notFound()` pass through and clears on navigation.
- **`proxy.ts` (project root or `src/`) replaces `middleware.ts` in Next.js 16 and exports `proxy`.** It runs on the Node.js runtime only and the runtime cannot be configured; keep `middleware.ts` only when it must stay on the Edge runtime. Give it a `matcher` that excludes `_next/static`, `_next/image`, and `public/`.
- **Metadata image functions (`opengraph-image`, `icon`) receive `params` and `id` as Promises, and `sitemap` receives `id` as a Promise.** `generateImageMetadata` still receives sync `params`.
- **Type route props with the generated helpers** (`PageProps<'/blog/[slug]'>`, `LayoutProps`, `RouteContext`) and run `next typegen` in CI.
- **Secure every `route.ts` handler with auth, validation, and rate limiting.**
- **`after(cb)` from `next/server` runs work after the response.** In Server Components, read `cookies()` and `headers()` before `after` and pass the values in; reading them inside the callback throws.
- **Validate every locale route param with `hasLocale` and call `notFound()` for unknown values.**

## Major — runtime and self-hosting

- **Default to the Node.js runtime.** Use Edge only for an established latency or geography requirement, with every dependency audited as Edge-compatible. `export const runtime = 'edge'` is deprecated, and Cache Components rejects any `runtime` export.
- **With `output: 'standalone'`, copy `public/` and `.next/static/` into the standalone directory.**
- **The default cache is per instance.** For multiple instances, set a shared `cacheHandler` (legacy ISR and fetch cache) and `cacheHandlers` (`'use cache'`), for example backed by Redis.
- **`NEXT_PUBLIC_*` values are inlined at build time.** Call `await connection()` before reading `process.env` when the value must be read at runtime.
- **Image optimization works in Docker (it uses `sharp`).** Use a custom `loader` for an external image CDN at scale.
