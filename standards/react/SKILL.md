---
name: react
description: Write correct, idiomatic React with TypeScript. Use when building or reviewing React components, hooks, or JSX — covers hook rules, component structure, TypeScript prop typing, and boundary safety.
metadata:
  targets: "React 19.x (19.3 current) · React Compiler 1.0 · TypeScript with @types/react 19"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - '**/*.tsx'
      - '**/*.jsx'
      - '**/*.test.tsx'
      - '**/*.spec.tsx'
    keywords:
      - component
      - hooks
      - useEffect
      - useState
      - useCallback
      - useMemo
      - useRef
      - useContext
      - useReducer
      - useEffectEvent
      - useSyncExternalStore
      - useId
      - useLayoutEffect
      - JSX
      - ReactNode
      - props
      - render
---
# React

Rules for React 19.x components and hooks with React Compiler 1.0 and `@types/react` 19. Framework rules (routing, caching, Server Actions) live in the framework's shelf, such as `nextjs/SKILL.md`.

## Tools first

Run ESLint with the web stack config (`stacks/web/eslint.config.js`: `eslint-plugin-react-hooks` recommended, `@eslint-react` recommended-type-checked, `typescript-eslint` strict type-checked) and `tsc --noEmit`. Fix everything they report before reading on, and never suppress a finding to make it pass. Setup: `refs/tooling.md`.

## Critical — hooks and effects

- **Dependency arrays must be exhaustive (`exhaustive-deps`).** Never suppress the linter; fix the logic by moving object creation into the effect, splitting the effect, or using `useEffectEvent`.
- **Never call hooks inside conditions, loops, nested functions, event handlers, class components, `try`/`catch`/`finally`, or after a conditional return.** `use()` is the one exception: it may be called conditionally.
- **Never read or write `ref.current` during render**, except the lazy-init check `if (ref.current === null)`. Read refs in effects and event handlers.
- **Never mutate state, props, or values captured by hooks.** Use spread or Immer.
- **Use `useEffect` only to sync with external systems.** Never store derived values; compute them during render or in a selector, and put event logic in event handlers. Prefer framework data APIs, route loaders, TanStack Query, or SWR over raw fetch effects.
- **Every effect that adds a listener, timer, observer, or subscription must return its cleanup** (`removeEventListener`, `clearTimeout`, `observer.disconnect()`). Use an `AbortController` for cancellable fetches and an `ignore` flag (checked before `setState`) for async work that cannot be aborted.
- **`useEffectEvent` (stable since React 19.2) gives an effect the latest props and state without re-running it.** Call it only from inside effects, never in render or event handlers. Never list it in a dependency array, never pass it to child components or other hooks, and never use it to skip a real dependency: a value that should re-run the effect stays in the array.

## Critical — boundary safety

- **Never use `dangerouslySetInnerHTML` without sanitizing through DOMPurify first.**
- **Never store tokens, JWTs, or secrets in `localStorage`, `sessionStorage`, client stores, or the JS bundle.** Keep sessions in `HttpOnly` cookies set by the server.
- **Block `javascript:` (and untrusted `data:`) URLs in `href` and `src`.** Allow only `http:` and `https:` for URLs that come from data, including values passed to `location.href` and `window.open`.
- **Never use `eval()` or `new Function(string)`.**
- **Never enforce permissions on the client.** Frontend checks are UX only; the backend validates every request.
- **`postMessage`: pass an exact `targetOrigin`, never `'*'`.** In the receiver, compare `event.origin` with `===` against an allowlist; never use `includes`, `endsWith`, or `startsWith` (a lookalike subdomain passes). Treat `event.data` as untrusted.
- **Check the security patch floor before other work.** Read the installed `react` and `react-dom` versions, and any `react-server-dom-*` package. At the time of `last_reviewed` the floor is 19.3.1, or 19.2.9 / 19.1.10 / 19.0.9 on older React 19 lines (GHSA-xqc2-xf4c-x3h3, a Critical remote-code-execution bug in React Server Components). Below the floor is a security defect to report first. The floor moves, so let `npm audit` or Dependabot track it. Next.js bundles its own React server packages, so also check `next` (`nextjs/SKILL.md`).

## Major — components and React 19 APIs

- **Write function components.** For error boundaries use `react-error-boundary`, or the framework's boundary (in the Next.js App Router, `error.tsx` or `catchError` from `next/error`); write a class boundary only when neither exists.
- **Wrap independently failing subtrees in error boundaries.** Boundaries do not catch errors in event handlers or async code; handle those explicitly.
- **Define components at module scope.** A nested component definition remounts on every render.
- **Use stable IDs as list keys, never the array index.** Use `useId` for accessibility IDs, never for keys.
- **Use a ternary (`cond ? <A /> : null`) instead of `&&` when the left side can be `0` or `''`**, because React renders the `0`.
- **Custom dialogs, menus, tabs, and compound widgets must implement keyboard interaction, focus management, and ARIA semantics**, or use a proven accessible primitive. Per-widget contract: `refs/component-patterns.md`.
- **Use Actions for forms and mutations:** `<form action={fn}>`, `useActionState` for result and pending state, `useFormStatus` in a child for submit state, and `useOptimistic` for optimistic UI.
- **`use(promise)` reads a Promise inside `<Suspense>`.** Create the Promise outside render (in a loader, Server Component, or cache), never inline in the component body.
- **Render `<Context value={...}>` directly**; `<Context.Provider>` is legacy. Stabilize provider `value` objects: an object, array, or function value must be stable; the compiler memoizes it, and without the compiler memoize it or split state and dispatch into separate contexts.
- **`ref` is a regular prop on function components; do not write new `forwardRef` wrappers.** Type a `ref` prop as `React.Ref<HTMLButtonElement>`, and extend native elements with `ComponentPropsWithoutRef<'button'>` (or `ComponentPropsWithRef<'button'>` when forwarding `ref`).

## Major — performance and SSR

- **Fetch independent data in parallel** with `await Promise.all([getUser(), getProducts()])`. Sequential `await` is the top cause of slow loads.
- **Memoization: when React Compiler is enabled, do not add new `useMemo`, `useCallback`, or `React.memo`; the compiler memoizes.** Keep existing manual memoization unless tests and profiling show removal is safe. Keep a manual `useMemo` or `useCallback` when the value is an effect dependency that must not re-fire the effect, and keep `memo` when profiling proves a win the compiler does not give. Without the compiler, do not memoize by default: measure first, then memoize only expensive items, observable identities, or stable callbacks passed to `memo` children.
- **No runtime `export *` barrel files over large folders; they break tree-shaking.** Curated or type-only barrels are fine when bundle analysis shows tree-shaking still works.
- **Never read `localStorage` or `window` in a `useState` initializer in code that server-renders.** The first client render then differs from the server and causes a hydration mismatch. Read stored values after mount or with `useSyncExternalStore` and a server snapshot, and wrap storage parse and write in `try/catch` so quota and private-mode failures do not crash the tree.
