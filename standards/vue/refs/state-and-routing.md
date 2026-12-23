---
last_reviewed: 2026-12-23
---

# Vue State, Routing and Data Fetching

Use this ref for Pinia stores, Vue Router and requests from components. In a Nuxt project, follow Nuxt's conventions for routing and server state.

## Critical — Pinia

- **Destructure state and getters only through `storeToRefs()`.** A plain `const { count } = store` copies the value once and never updates. Actions can be destructured directly from the store.

```ts
const store = useCartStore()
const { items, total } = storeToRefs(store)
const { addItem } = store
```

- **Return every state property from a setup store.** Pinia does not track a `ref` that you leave out, so it is missing from server-rendered state, dev tools and plugins.
- **Call `useXStore()` inside setup, an action or a guard, never at the top level of a module.** At module level it can run before Pinia is installed and throw. In server-rendered code outside a component, pass the request's own Pinia: `useXStore(pinia)`.
- **Serialize server state with `devalue`, not `JSON.stringify()`, when you write it into the page.** Unescaped state lets a user's text close the script tag and run code. Restore the state in the browser before the first `useXStore()` call.

## Major — Vue Router

- **Return a value from a navigation guard; do not call `next()`.** Return `false` to cancel, a route or path to redirect, and nothing to continue. `next()` is deprecated since Vue Router 5.0.3 and logs a warning. Leave working `next()` guards alone unless the task touches them.
- **React to param changes, because Vue Router reuses the component.** Going from `/users/1` to `/users/2` does not run setup or `onMounted` again. Watch `() => route.params.id`, or use `onBeforeRouteUpdate()`.
- **Do not rely on `beforeEnter` for a check that depends on params, query or hash.** It runs only when the route is entered from a different one. Use `router.beforeEach()` or `onBeforeRouteUpdate()` for later changes.

## Major — Data fetching

- **Use the query library that is already installed**, whether that is TanStack Vue Query or Pinia Colada, instead of a hand-written watcher. Do not add a library, or swap one for the other, unless the user asks.
- **Keep query keys reactive.** A plain prop value in the key is copied once, so the query never runs again when the prop changes. In TanStack Vue Query, put a `ref` or a getter in the key. In Pinia Colada, make the whole key a function.

```ts
useQuery({ queryKey: ['user', () => userId], queryFn: () => getUser(userId) }) // Vue Query
useQuery({ key: () => ['user', userId], query: () => getUser(userId) })        // Pinia Colada
```

- **Do not copy query results into a Pinia store.** The copy goes stale when the query refetches. Keep server data in the query cache, and use Pinia for state that the client owns.
