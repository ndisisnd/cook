---
last_reviewed: 2026-12-16
---

# Rendering And Caching

Depth for cache directives, invalidation and streaming. The model decision and the shared-cache security rules live in `SKILL.md`.

## Major — pick one cache model

Read `next.config.*` first. Never mix the two models in one project: no `'use cache'` together with `fetch` cache options or segment `revalidate`.

| Need | `cacheComponents: true` | `cacheComponents` off (legacy) |
|---|---|---|
| Static, rarely changes | `'use cache'` + `cacheLife('max')` | `fetch(url, { cache: 'force-cache' })`, `generateStaticParams()` |
| Periodic refresh | `'use cache'` + `cacheLife('hours')` | `next: { revalidate: N }` or `export const revalidate = N` |
| Invalidate on mutation | `cacheTag('posts')` + `updateTag` / `revalidateTag` | `next: { tags: ['posts'] }` + same APIs |
| Per-request / personalized | Default (uncached); wrap in `<Suspense>` | `cache: 'no-store'`, `cookies()`, `headers()`, `dynamic = 'force-dynamic'` |
| Static shell + dynamic holes | Default (PPR) | Not available; stream with `<Suspense>` |

## Major — Cache Components rules

- **Set `partialPrefetching: true` next to `cacheComponents: true`**; leaving it unset logs a warning. Set it `false` only while migrating an app that adopted Cache Components before 16.4.
- **Remove the segment configs `dynamic`, `revalidate`, `fetchCache`, `dynamicParams`, and `runtime`** (they are build errors). `experimental_ppr`, `experimental.ppr`, `experimental.dynamicIO`, and `experimental.useCache` are removed. Cache Components need the Node.js runtime.
- **Set `cacheLife()` in every cached scope** with a profile: `'seconds'`, `'minutes'`, `'hours'`, `'days'`, `'weeks'`, `'max'`, or `'default'`. Give long-lived caches a `cacheTag()` (or fetch tags on the legacy model).
- **Inside a `'use cache'` function, React `cache()` has an isolated scope.** Pass data in as arguments.
- **`new Date()`, `Date.now()`, `Math.random()`, and `crypto.randomUUID()` during prerender fail the build.** Wrap the reader in `<Suspense>` and `await connection()` (from `next/server`) first, or move it to a Client Component.
- **`'use cache'` entries are in memory per instance.** Use `'use cache: remote'` or a `cacheHandlers` config when entries must be shared across instances. Since 16.5, `'use cache: remote'` entries carry over to a new deployment when the function, its imports, and the `process.env` values it reads are unchanged; a dynamic read such as `process.env[name]` falls back to a per-deployment key.

## Major — invalidation

| API | Where | Semantics |
|---|---|---|
| `updateTag(tag)` | Server Actions only | Expire now; next read waits for fresh data (read-your-writes) |
| `revalidateTag(tag, 'max')` | Server Actions, Route Handlers | Stale-while-revalidate; profile argument required in 16 |
| `revalidatePath(path)` | Server Actions, Route Handlers | Invalidate a route path |
| `refresh()` | Server Actions only | Refresh the client router without touching tags |

- **Use `updateTag` after mutations the user must see, and `revalidateTag(tag, 'max')` from webhooks or where brief staleness is fine.** Never use `router.refresh()` as the primary invalidation.

## Major — streaming

- **With Cache Components, pass the `params` or `searchParams` promise into the `<Suspense>`-wrapped child and `await` it there.** With `generateStaticParams` and no Partial Prefetching, await `params` outside `<Suspense>` to keep ISR for unlisted paths.
- **`useSearchParams()` consumers always need a `<Suspense>` boundary in prerendered routes.**
- **With Cache Components, `usePathname()`, `useParams()`, and `useSelectedLayoutSegment(s)()` suspend when the path has unknown dynamic params**; wrap the reading leaf in `<Suspense>` or the build fails.
- **With Cache Components, recently visited routes stay mounted in `<Activity mode="hidden">`.** State and form inputs persist on back-navigation, so reset dropdowns, dialogs, and post-submit form state explicitly.
