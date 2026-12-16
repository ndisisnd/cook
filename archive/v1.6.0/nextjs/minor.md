# nextjs: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 61.

## `standards/nextjs/SKILL.md`

- Exports: prefer named, except where Next.js requires default (`page`, `layout`, `template`, `loading`, `error`, `global-error`, `not-found`, `default`, metadata image files, `next.config.ts`). `route.ts` exports named HTTP methods; `proxy.ts` exports `proxy`.  <!-- L46 -->
- Define actions in `actions.ts` files marked `'use server'`; avoid inline actions that close over component scope.  <!-- L64 -->

## `standards/nextjs/refs/app-router.md`

- `forbidden()` (403) and `unauthorized()` (401) from `next/navigation` are still experimental: they need `experimental.authInterrupts: true`. Do not call them in the root layout or inside a `try/catch`.  <!-- L32 -->

## `standards/nextjs/refs/architecture.md`

- Use Feature-Sliced Design (FSD) only for apps expected to grow past about 20 features. Smaller apps: module-based folders, thin pages.  <!-- L8 -->
- FSD layers import downward only: `app` -> `widgets` -> `features` -> `entities` -> `shared`. No same-layer cross-slice imports. Each slice exposes a public `index.ts`.  <!-- L9 -->
- `app/` holds Next.js routing files only. `page.tsx` and `layout.tsx` stay thin wrappers: no business logic, direct fetch, or `useEffect`.  <!-- L11 -->
- Packages that touch `window` fail in Server Components (`window is not defined`, `Can't resolve 'fs'`). Wrap them in a `'use client'` component, or load with `next/dynamic` and `ssr: false` (allowed only inside a Client Component).  <!-- L19 -->
- Do not hide Node-only imports in client bundles with `resolveAlias` stubs; refactor the import instead.  <!-- L20 -->
- Analyze size: `next analyze` (Turbopack, 16.1+; `--output` writes `.next/diagnostics/analyze`). Webpack builds use `@next/bundle-analyzer` with `ANALYZE=true`. The old `experimental-analyze` name is gone.  <!-- L28 -->
- Move heavy render-only work (syntax highlighting, markdown, charts without interaction) into Server Components.  <!-- L29 -->
- Cross-slice imports in the same layer.  <!-- L47 -->
- Premature `entities/`.  <!-- L50 -->

## `standards/nextjs/refs/data-fetching.md`

- Client-side fetching (TanStack Query, SWR) is only for live, user-specific data: `react/refs/state-management.md`.  <!-- L22 -->
- Backend-for-frontend: same shape (`server-only`, token read server-side, DTO mapping). Tag upstream fetches (`next: { tags }` legacy, `cacheTag()` with `'use cache'`).  <!-- L57 -->

## `standards/nextjs/refs/i18n.md`

- 1. Install `next-intl`; create `messages/en.json` and one file per locale.  <!-- L8 -->
- 2. Define locales once in `src/i18n/routing.ts` with `defineRouting`.  <!-- L9 -->
- 3. Detect locale in `src/proxy.ts` with `next-intl/middleware`.  <!-- L10 -->
- 4. Put routes under `app/[locale]/`; the root layout is `app/[locale]/layout.tsx`.  <!-- L11 -->
- 5. Load messages server-side in `src/i18n/request.ts`.  <!-- L12 -->
- 6. Add `hreflang` alternates in `generateMetadata`.  <!-- L13 -->
- 7. Pre-render locales with `generateStaticParams`; run `next build` and confirm each locale path renders.  <!-- L14 -->
- Prefer URL-first locale routing for SEO. Use one URL pattern consistently.  <!-- L33 -->
- Pages Router uses the `i18n` key in `next.config.js` instead.  <!-- L34 -->
- Without a library, follow the same shape: `app/[lang]/`, `hasLocale` check plus `notFound()`, a `server-only` `getDictionary`.  <!-- L35 -->
- 16.3+: `next/root-params` (stable). 16.0-16.2: enable `experimental: { rootParams: true }` in `next.config` (also on with `cacheComponents`), or use next-intl `requestLocale` (`const locale = await requestLocale`).  <!-- L57 -->
- Root-param getters work in Server Components only. They throw in Client Components, Server Actions, and Route Handlers. The param must be a root segment, with no `app/layout.tsx` above it.  <!-- L58 -->
- Load messages on the server. Pass only the needed namespaces to `NextIntlClientProvider`.  <!-- L60 -->
- Type message keys. Do not import JSON directly in components. Do not parse locale cookies on the client.  <!-- L61 -->
- Use `useIntl().formatMessage()` for dynamic strings, `<FormattedMessage />` for static text, dot-notated keys.  <!-- L65 -->
- Initialize `IntlProvider` with the server-selected locale and messages to avoid hydration mismatch.  <!-- L66 -->
- Generate `hreflang` alternates through the metadata API. Make canonical URLs match the locale pattern.  <!-- L70 -->
- Hardcoded user-facing strings in JSX.  <!-- L74 -->
- Client-side translation bundles for content that can load server-side.  <!-- L75 -->
- Mixed URL locale patterns.  <!-- L76 -->
- Inline localized conditionals such as `condition ? 'Yes' : 'No'`; use distinct keys.  <!-- L78 -->

## `standards/nextjs/refs/pages-router.md`

- Return `{ notFound: true }` for missing data. Return only serializable props (no `Date`, `undefined`).  <!-- L10 -->
- Locale routing uses the `i18n` key in `next.config.js`.  <!-- L16 -->
- `next-redux-wrapper` / `HYDRATE` and per-request Zustand factories apply here only. See `refs/state-management.md`.  <!-- L17 -->
- Do not make Pages Router default exports `async`.  <!-- L24 -->

## `standards/nextjs/refs/rendering-and-caching.md`

- Draft mode: never call `draftMode().enable()` / `disable()` inside a cached function (it throws). Read `draftMode().isEnabled` outside the cached scope and choose the cached or uncached path there; do not let a cached function return draft-only content.  <!-- L31 -->
- `unstable_cache` is not deprecated, but `'use cache'` replaces it for most uses in 16. Migrate a function whole, never by wrapping. Keep existing `unstable_cache` only on the legacy model, or for non-`fetch` data that must survive a redeploy.  <!-- L32 -->

## `standards/nextjs/refs/security.md`

- Keep secrets out of inline action closures. Next.js encrypts closed-over values, but do not rely on that alone.  <!-- L97 -->
- Server Actions are POST-only. Next.js compares the `Origin` host with `Host` / `X-Forwarded-Host` and aborts a mismatch. A request with no `Origin` header is allowed with a warning.  <!-- L102 -->
- Enable `experimental.taint: true` to use `experimental_taintObjectReference` and `experimental_taintUniqueValue` as an extra guard. Taint tracks the object reference or the exact value only: a copy or a derived string is untainted. It does not replace DTO filtering.  <!-- L109 -->

## `standards/nextjs/refs/server-actions.md`

- Put actions in `actions.ts` files that start with `'use server'`. Avoid inline actions that close over component scope.  <!-- L8 -->

## `standards/nextjs/refs/state-management.md`

- Pages Router `next-redux-wrapper` / `HYDRATE` patterns in new App Router code.  <!-- L107 -->

## `standards/nextjs/refs/styling-and-optimization.md`

- Runtime CSS-in-JS (MUI/Emotion, styled-components, Chakra) forces `'use client'` across trees. Avoid by default.  <!-- L9 -->
- Libraries that inject styles at runtime (Ant Design) need a `'use client'` registry that collects styles with `useServerInsertedHTML` and flushes them during SSR. Do not mix Ant Design with MUI or Bootstrap.  <!-- L11 -->
- `images.qualities` defaults to `[75]` only. A `quality` prop outside the list is coerced to the nearest entry; direct `/_next/image?q=` requests with other values return 400. Add every quality you use.  <!-- L24 -->
- `images.minimumCacheTTL` defaults to 14400 (4 hours), was 60 seconds.  <!-- L25 -->
- `images.imageSizes` no longer includes `16`.  <!-- L26 -->
- `images.maximumRedirects` defaults to 3.  <!-- L27 -->
- Local images with a query string (`/photo.png?v=1`) need `images.localPatterns` with a matching `search`.  <!-- L29 -->
- Load third-party scripts with `next/script`: `afterInteractive` for analytics, `lazyOnload` for chat/embeds, `beforeInteractive` only for critical scripts (root layout only).  <!-- L43 -->
- Analyze with `next analyze` (Turbopack) or `@next/bundle-analyzer` (Webpack). See `refs/architecture.md`.  <!-- L47 -->
- Runtime CSS-in-JS broadly in RSC trees.  <!-- L54 -->
- Third-party scripts inserted manually into `<head>`.  <!-- L58 -->
- `quality` values missing from `images.qualities`.  <!-- L59 -->

## `standards/nextjs/refs/testing.md`

- Jest: wrap config with `nextJest({ dir: './' })` from `next/jest.js`. It handles SWC transform, CSS/image/`next/font` mocks, and `.env` loading. Do not hand-roll `babel-jest`.  <!-- L9 -->

## `standards/nextjs/refs/tooling.md`

- Validate env at startup with Zod or equivalent in a `server-only` module. `NEXT_PUBLIC_*` inlining: `refs/app-router.md`.  <!-- L50 -->
- `next build --debug-prerender` gives readable prerender stack traces. Never deploy its output.  <!-- L76 -->
