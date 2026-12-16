---
last_reviewed: 2026-12-16
---
# React State Management

Rules for Context, Zustand, Redux Toolkit, TanStack Query and URL state (Zustand 5, TanStack Query 5, Redux Toolkit 2).

## Critical — server rendering

- **Never use a module-level store for per-request data under SSR.** It is shared across requests and leaks one user's data to another. Create the store per request inside a Client Component provider (`useState(() => createStore(initial))`, or `makeStore()` for Redux Toolkit) and pass it down through context.

## Major — choosing the owner

Start at the top and move down only when the lower scope is needed.

| Scope | Tool |
|---|---|
| One component | `useState`; `useReducer` for a state machine; keep local UI state near its consumer |
| Siblings | Lift state to the nearest common parent |
| Low-frequency global (theme, locale, auth session) | Context |
| Small independent shared atoms | Jotai |
| Server / async data | Server Components where the framework has them; otherwise TanStack Query or SWR |
| Shareable filter, sort, page, tabs | URL search params |
| Existing Redux app | Redux Toolkit, with a per-request store under SSR |

- **Never copy server data into `useState` or a client store**; the server render or the query cache owns it.
- **Keep filter, sort and pagination in the URL only.** Do not duplicate the same state in the URL and `useState`.

## Major — Zustand and Redux Toolkit

- **Always select a slice: `useStore((s) => s.user)`.** Never call `useStore()` with no selector.
- **A selector that returns a new object or array on each call needs `useShallow`**; Zustand 5 loops infinitely otherwise.
- **Use `create<State>()(middleware(...))` (curried) for TypeScript** with `devtools` or `persist`.
- **Redux Toolkit uses feature slices with granular `useSelector`.** Derive filtered or sorted data in selectors, and use RTK Query for Redux-owned server data.

## Major — TanStack Query

- **Query keys must contain every variable that changes the result**, such as `['users', { orgId, page }]`. Build them from a key factory.
- **Every mutation must invalidate, update, or remove each affected key** with `queryClient.invalidateQueries({ queryKey })`.
- **A `queryFn` using `fetch` must throw on `!res.ok`**; `fetch` does not reject on HTTP errors.
- **Override `retry` for non-idempotent or user-blocking flows.**
- **Version 5 renamed the cache options.** Inactive data stays cached until `gcTime` (default 5 minutes); `isLoading` means `isPending && isFetching`; there is no `cacheTime` and no `onSuccess` on queries.
