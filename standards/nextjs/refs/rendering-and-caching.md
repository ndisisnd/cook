---
last_reviewed: 2026-12-14
---

# Rendering And Caching

Use this ref when selecting static, cached, or request-time rendering, streaming, PPR, cache directives, or invalidation.

## Pick One Cache Model

Read `next.config.*` first. Never mix the two models in one project.

| Need | `cacheComponents: true` | `cacheComponents` off (legacy) |
|---|---|---|
| Static, rarely changes | `'use cache'` + `cacheLife('max')` | `fetch(url, { cache: 'force-cache' })`, `generateStaticParams()` |
| Periodic refresh | `'use cache'` + `cacheLife('hours')` | `next: { revalidate: N }` or `export const revalidate = N` |
| Invalidate on mutation | `cacheTag('posts')` + `updateTag` / `revalidateTag` | `next: { tags: ['posts'] }` + same APIs |
| Per-request / personalized | Default (uncached); wrap in `<Suspense>` | `cache: 'no-store'`, `cookies()`, `headers()`, `dynamic = 'force-dynamic'` |
| Static shell + dynamic holes | Default (PPR) | Not available; stream with `<Suspense>` |

Cache Components rules:

- Enable with `cacheComponents: true`. Next.js 16.4 docs also set `partialPrefetching: true` explicitly; leaving it unset logs a warning. Set it `false` only while migrating an app that adopted Cache Components earlier.
- Remove segment configs `dynamic`, `revalidate`, `fetchCache`, `dynamicParams`, and `runtime` (build errors). `experimental_ppr`, `experimental.ppr`, `experimental.dynamicIO`, and `experimental.useCache` are removed.
- `generateStaticParams` must return at least one param; an empty array errors.
- `'use cache'` functions must be async; arguments and return values must be serializable.
- Do not read `cookies()`, `headers()`, or `searchParams` inside `'use cache'`. Read them outside and pass values as arguments.
- Set `cacheLife()` in every cached scope. Profiles: `'seconds'`, `'minutes'`, `'hours'`, `'days'`, `'weeks'`, `'max'`, `'default'`.
- Cache Components need the Node.js runtime.
- `new Date()`, `Date.now()`, `Math.random()`, and `crypto.randomUUID()` during prerender fail the build. Wrap the reader in `<Suspense>` and `await connection()` (from `next/server`) first, or move it to a Client Component.
- `'use cache'` entries are in-memory per deployment. Use `'use cache: remote'` or a `cacheHandlers` config when entries must be shared across instances.
- Pass user, tenant, and locale identity into a cached function as plain string arguments (IDs, not objects or binary values). Arguments and captured outer variables form the cache key; binary arguments could collide in the key before 16.4.5 (GHSA-rhh4-g77r-r9qj).
- Never call a `'use cache'` function through `unstable_cache()`. On 16.3.0-16.4.4 a cold-start race could serve one tenant's cached data to other tenants when the function read a root param such as tenant or locale (GHSA-mfr8-8qww-v76h, fixed in 16.4.5). Outside that race the nesting throws an "unsupported" error.
- Draft mode: never call `draftMode().enable()` / `disable()` inside a cached function (it throws). Read `draftMode().isEnabled` outside the cached scope and choose the cached or uncached path there; do not let a cached function return draft-only content.
- `unstable_cache` is not deprecated, but `'use cache'` replaces it for most uses in 16. Migrate a function whole, never by wrapping. Keep existing `unstable_cache` only on the legacy model, or for non-`fetch` data that must survive a redeploy.

```tsx
// lib/posts.ts
import 'server-only';
import { cacheLife, cacheTag } from 'next/cache';

export async function getPosts() {
  'use cache';
  cacheLife('hours');
  cacheTag('posts');
  return db.post.findMany({ orderBy: { createdAt: 'desc' } });
}
```

Static shell with streaming holes: wrap each request-time child (for example one that reads `cookies()`) in its own `<Suspense fallback={...}>`. The legacy model streams the same way; only the data function changes to `fetch(url, { next: { revalidate: 3600, tags: ['posts'] } })`.

## Invalidation

| API | Where | Semantics |
|---|---|---|
| `updateTag(tag)` | Server Actions only | Expire now; next read waits for fresh data (read-your-writes) |
| `revalidateTag(tag, 'max')` | Server Actions, Route Handlers | Stale-while-revalidate; profile argument required in 16 |
| `revalidatePath(path)` | Server Actions, Route Handlers | Invalidate a route path |
| `refresh()` | Server Actions only | Refresh the client router without touching tags |

Use `updateTag` after user mutations the user must see. Use `revalidateTag(tag, 'max')` from webhooks and where brief staleness is fine.

## Streaming

- With Cache Components, pass the `params` / `searchParams` promise into the `<Suspense>`-wrapped child and `await` it there. With `generateStaticParams` and no Partial Prefetching, await `params` outside `<Suspense>` to keep ISR for unlisted paths.
- `useSearchParams()` always needs a `<Suspense>` boundary in prerendered routes.
- With Cache Components, `usePathname()`, `useParams()`, and `useSelectedLayoutSegment(s)()` suspend when the path has unknown dynamic params; wrap the reading leaf in `<Suspense>` or the build fails.
- Waterfalls: `react/refs/performance.md`.

## Navigation State

With Cache Components, recently visited routes stay mounted in `<Activity mode="hidden">`. `useState` and form inputs persist on back-navigation; effects clean up and re-run. Reset dropdowns, dialogs, and post-submit form state explicitly.

## Anti-Patterns

- Mixing `'use cache'` with `fetch` cache options or segment `revalidate`.
- `revalidateTag(tag)` without the second argument.
- `updateTag` or `refresh` called outside a Server Action.
- `cookies()` / `headers()` inside a `'use cache'` scope.
- `unstable_cache()` wrapping or calling a `'use cache'` function.
- Per-user or per-tenant data cached under a key without the user or tenant ID.
- Long-lived caches without `cacheTag()` or fetch tags.
- `router.refresh()` as primary invalidation.
