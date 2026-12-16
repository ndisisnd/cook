---
name: nextjs
description: Write and review modern Next.js App Router code with secure RSC boundaries, direct server data access, async route APIs, Server Actions, rendering/cache strategy, and legacy Pages Router awareness.
metadata:
  targets: "Next.js 16.x (16.5 current) · React 19.x · Node.js 26 LTS recommended (24 in maintenance; Next minimum 20.9, EOL)"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - 'app/**/*.tsx'
      - 'src/app/**/*.tsx'
      - 'app/**/*.jsx'
      - 'src/app/**/*.jsx'
      - 'app/**/page.tsx'
      - 'app/**/layout.tsx'
      - 'app/**/loading.tsx'
      - 'app/**/actions.ts'
      - 'src/app/**/actions.ts'
      - 'app/**/route.ts'
      - 'src/app/**/route.ts'
      - 'pages/**/*.tsx'
      - 'pages/**/*.ts'
      - 'proxy.ts'
      - 'middleware.ts'
      - 'app/**/*.css'
      - 'src/app/**/*.css'
      - 'app/**/*.test.{ts,tsx}'
      - 'src/app/**/*.test.{ts,tsx}'
      - 'next.config.js'
      - 'next.config.ts'
    keywords:
      - Next.js
      - App Router
      - Pages Router
      - Server Component
      - Client Component
      - Server Action
      - use client
      - use server
      - use cache
      - hydration
      - proxy
      - middleware
      - cache
      - revalidateTag
      - revalidatePath
      - force-cache
      - no-store
      - generateStaticParams
      - PPR
      - next/image
      - next/font
      - next-intl
      - Turbopack
---

# Next.js

Rules for Next.js 16.x App Router code on React 19.x. Run Node.js 26 LTS; Node 24 is in maintenance, and Next.js still accepts 20.9+, which is end-of-life. Generic React rules live in `react/SKILL.md`; a `pages/`-only project loads `refs/pages-router.md` instead of the App Router rules.

## Tools first

Run `next build` and ESLint with `eslint-config-next/core-web-vitals` on top of the web stack config; fix everything they report before reading on. `next build` type-checks un-awaited `params` and `cookies()`, and fails on a parallel slot with no `default.tsx`, a `useSearchParams()` with no `<Suspense>`, and a `server-only` module imported into client code. Let `npm audit`, Dependabot, or `next upgrade --ci` (since 16.5) flag the patch floor. Setup: `refs/tooling.md`.

## Critical — security patch floor

- **Read the installed `next`, `react`, and `react-dom` versions from the lockfile before any other work.** A version below the floor is a security defect: report it first, before the requested change. Never start work on such a project without reporting it.
- **Floor at the time of `last_reviewed`: `next` 16.5.2 or later on 16.x, or 15.5.31 or later on 15.x** (the 2026-12-15 security release that was announced for the 16.5.x line). Earlier floors (16.5.0, 16.4.5 on the 16.4 line, 15.5.29) are no longer enough, and no other 16.x or 15.x line is patched. React floor: `react/SKILL.md`.
- **The floor rises about monthly; never treat a hard-coded version as the current floor without checking the advisories.** Sources: the Next.js blog security posts, the React blog, and the GitHub security advisories for `vercel/next.js` and `facebook/react`.

## Critical — Server Actions, Route Handlers and proxy

- **Every Server Action is a public POST endpoint**, reachable even when no UI imports it. Start the file with `'use server'`, validate input with Zod or equivalent, then authenticate and authorize inside the action. A page-level or layout auth check does not protect it.
- **Check ownership of the specific resource inside the action or handler, not only login state (IDOR).**
- **Return only what the UI needs from an action, never full DB records**; return values are serialized to the client.
- **Route Handlers have no built-in CSRF check.** Authenticate, authorize, and validate every `route.ts` handler, and verify `Origin` on state-changing ones.
- **Use `proxy.ts` (Node.js runtime only) for optimistic auth redirects and security headers.** It is not authorization and does not replace auth checks in the DAL, Server Actions, and Route Handlers. A `matcher` that skips a page also skips that page's Server Actions.
- **Set auth cookies with `(await cookies()).set(...)` using `httpOnly`, `secure`, and `sameSite`.** Token storage: `react/SKILL.md`.

## Critical — server and client data boundary

- **Never pass secrets or raw ORM/DB objects to the client**, including values captured by inline Server Action closures. Use DTOs and `import 'server-only'`.
- **Mark DAL, secret, and DB modules with `import 'server-only'` and browser-only modules with `import 'client-only'`**, so the build fails on a wrong-side import. Client Components reach the DAL only through Server Actions or Route Handlers.
- **Only `NEXT_PUBLIC_*` env vars reach the client; never give a secret that prefix.** They are inlined at build time.
- **Do not cache user-specific data in shared caches.** A `'use cache'` entry is shared by every request with the same arguments: read `cookies()` and `headers()` outside the cached function and pass user, tenant, and locale identity in as plain string arguments.
- **Never call a `'use cache'` function through `unstable_cache()`**; on 16.3.0 to 16.4.4 it served one tenant's data to another (GHSA-mfr8-8qww-v76h), and later versions throw. Migrate a function whole, never by wrapping.

## Major — cache model

Check `next.config.*` for `cacheComponents: true` before writing caching code. One model per project; detail and the invalidation table live in `refs/rendering-and-caching.md`.

- **New project:** set `cacheComponents: true` and `partialPrefetching: true` together, at the top level of `next.config` (not under `experimental`). `create-next-app` writes both since 16.4.
- **Existing app on the legacy model:** keep it for feature work, and never switch models (or turn on `reactCompiler`) inside a feature or an upgrade. Next.js recommends Cache Components for every app since 16.4 and plans to make it always on in Next.js 17, so schedule the move as its own change.
- **On:** data is dynamic by default. Cache with `'use cache'` plus `cacheLife()` and `cacheTag()`. Do not export `dynamic`, `revalidate`, `fetchCache`, `dynamicParams`, or `runtime`. Wrap request-time reads (`cookies()`, `headers()`, `searchParams`) in `<Suspense>`.
- **Off (legacy):** cache with `fetch` options (`force-cache`, `next: { revalidate, tags }`) and segment config, with no `'use cache'`. Existing apps only.
- **`revalidateTag(tag, 'max')` needs two arguments in 16**; `updateTag(tag)` and `refresh()` work in Server Actions only.

## Major — components and data access

- **Keep pages and layouts as Server Components unless they need hooks, browser APIs, or event handlers.** A `'use client'` file pulls every module it imports into the client bundle, so push it down to the smallest interactive leaf; never put it on the root, a layout, or a page because one leaf is interactive.
- **Compose Server Components through Client Component `children`; never import one into a Client Component.**
- **Server-to-Client props must be React-serializable.** `Date`, `Map`, `Set`, `bigint`, typed arrays, Promises, JSX and Server Functions cross as they are, so do not convert them to strings or arrays. Class instances, non-Server functions, unregistered symbols, and null-prototype objects are forbidden.
- **Avoid browser-only or non-deterministic values (`window`, `Date.now()`, `Math.random()`) in the initial render.**
- **Fetch in async Server Components or call DAL and service functions directly. Never fetch your own `/api` route from server code.**
- **DAL functions verify auth and check authorization against the specific resource, return DTOs, and wrap shared reads in React `cache()` to dedupe them within one render.** Throw typed errors from the DAL and map them with `notFound()` or `redirect()` at the route.
- **Stream slow or dynamic regions with `<Suspense>`; avoid root-level sequential awaits**, and start independent reads in parallel.

## Major — App Router conventions

- **Always `await` `params`, `searchParams`, `cookies()`, `headers()`, and `draftMode()`**; sync access is removed in 16.
- **Every parallel route slot (`@modal`) needs a `default.tsx`**; builds fail without it.
- **Server Action flow: validate, authenticate, mutate, then `updateTag()`, `revalidateTag(tag, 'max')` or `revalidatePath()`, then return a minimal result or `redirect()`.**
- **Actions used with `useActionState` take `(prevState, formData)` and return validation errors as state instead of throwing.** `<form action={fn}>` works before hydration (progressive enhancement); call an action outside a form inside `startTransition`.
- **Never wrap `redirect()` or `notFound()` in a `try/catch` that swallows it.** Call it after the `try/catch` block. Form hooks: `react/SKILL.md`.
- **Use `next/image` instead of `<img>` and `next/font` instead of Google Fonts `<link>` tags.**
- **Vitest and Jest cannot render `async` Server Components.** Unit-test synchronous Server and Client Components only; test `async` ones with Playwright, or extract their logic into plain functions.
