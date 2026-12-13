---
name: cook-web
description: Rules for TypeScript + React + Vite + Vitest web code that the stack's tsc and ESLint config cannot check. Use when writing, reviewing or testing code in a project that uses the cook web stack.
targets: "TypeScript 7.0 · React 19.3 · Vite 8 · Vitest 5 · ESLint 10 + typescript-eslint 8 · MSW 3"
last_reviewed: 2026-12-14
---

# cook web stack

`tsc --noEmit` and ESLint already enforce the mechanical rules. Fix what they report. Do not suppress it.
This file holds only rules that a tool cannot check: version changes since 2025, and judgment calls.

## Code

1. **Keep the TypeScript alias.** `tsc` is TypeScript 7 (package `@typescript/native`). The `typescript` package name points to `@typescript/typescript6`, because typescript-eslint 8 needs the TypeScript 6 API (its peer range stops below 6.1). Keep the alias until typescript-eslint accepts TypeScript 7. Do not "fix" it.
2. **TypeScript 7 removed old options.** `baseUrl`, `moduleResolution: node10 | classic`, `target: es5`, `downlevelIteration`, `module: amd | umd | system | none` and `esModuleInterop: false` are errors. Delete them. Never add `ignoreDeprecations`. Write `paths` relative to the project root.
3. **`types` is empty by default.** Global types load only when listed in `tsconfig.json` `types`. The stack lists `vite/client`. Add `node` only for code that runs in Node.
4. **Replace `enum` with a const object.** `erasableSyntaxOnly` bans `enum`, runtime `namespace` and parameter properties. Use this pattern:
   ```ts
   export const Status = { Active: 'active', Disabled: 'disabled' } as const;
   export type Status = (typeof Status)[keyof typeof Status];
   ```
5. **Parse data at the boundary.** Treat values from `fetch`, `JSON.parse`, storage, URL params, `postMessage` and env as `unknown`. Validate them with the project's schema library or a type guard. Never cast them with `as`.
6. **React Compiler memoizes.** When the compiler is on, do not add new `useMemo`, `useCallback` or `memo`. Keep the existing ones unless tests and profiling show that removal is safe.
7. **`useEffect` only syncs with external systems.** Compute derived values during render. Put event logic in the event handler. Fetch data through the project's data library or route loader, not a raw effect.
8. **Cancel async work in effects.** Pass an `AbortController` signal to `fetch`. For work you cannot abort, set an `ignore` flag in the cleanup and check it before you set state.
9. **`useEffectEvent` (stable since React 19.2)** gives an effect the latest props without re-running it. Call it only inside effects. Never list it in dependencies, pass it to children, or use it to skip a real dependency. Do not write `useLatest` or `usePrevious` ref helpers.
10. **Use React 19 form APIs for mutations.** Use `<form action={fn}>`, `useActionState` for result and pending state, `useFormStatus` in a child, and `useOptimistic`. Create a promise for `use()` outside render, never in the component body.
11. **Subscribe with `useSyncExternalStore`.** Define `subscribe` at module scope. Return a cached or primitive snapshot. Pass `getServerSnapshot` when the code renders on the server.
12. **Sanitize before `dangerouslySetInnerHTML`.** The lint rule bans it. If HTML must render, sanitize it with DOMPurify. Then add `// eslint-disable-next-line @eslint-react/dom-no-dangerously-set-innerhtml -- sanitized by DOMPurify`.
13. **Allow only `http:` and `https:` URLs from data.** Lint catches only literal `javascript:` URLs. Check the protocol of any URL from data before you use it in `href`, `src`, `location` or `window.open`. Never put data into CSS `url()` or style values.
14. **Keep secrets off the client.** Store session tokens in `HttpOnly` cookies, never in `localStorage`, `sessionStorage` or state. Vite exposes `VITE_*` variables to the bundle, and the whole bundle is public. Client-side permission checks are for UX only; the server decides.
15. **Check message origins.** Call `postMessage` with an exact `targetOrigin`, never `'*'`. In the receiver, compare `event.origin` with `===` against an allowlist.
16. **Suppress one line, with a reason.** Write `// eslint-disable-next-line <rule> -- <reason>` or `// @ts-expect-error <reason>`. Never disable a rule for a whole file.
17. **Make custom widgets accessible.** No accessibility lint plugin supports ESLint 10 yet. Every control needs a label and keyboard access. Dialogs, menus and tabs also need focus management and ARIA roles, or use an accessible primitive. Never remove the focus outline without a `:focus-visible` style. Size text in `rem` and never disable zoom. Respect `prefers-reduced-motion`. Never show state by colour alone.

## Tests

18. **Vitest 5 clears mocks before each test.** Set mock return values in the test or in `beforeEach`. Do not add `vi.clearAllMocks()`. The stack config also restores mocks and unstubs globals.
19. **Vitest 5 fails an un-awaited async assertion.** Always write `await expect(promise).resolves…` or `await expect(promise).rejects…`.
20. **Vitest 5 does not search parent folders for a config.** Run it from the project root. Reports and attachments go to `.vitest/`, so add `.vitest/` to `.gitignore`.
21. **Merge the Vite config when one exists.** A separate `vitest.config.ts` ignores the plugins and aliases in `vite.config.ts`. Use `mergeConfig(viteConfig, defineConfig({ test: … }))` from `vitest/config`.
22. **Test what the user sees.** Query with `getByRole(…, { name })` first, then `getByLabelText`, then `getByText`. Use `getByTestId` last. Use `findBy*` for elements that appear later, and `queryBy*` only to check absence. Do not wrap Testing Library calls in `act()`.
23. **Drive the UI with `userEvent`.** Call `const user = userEvent.setup()` before `render`, then `await user.click(…)`. With fake timers, pass `advanceTimers: vi.advanceTimersByTime` to `setup`.
24. **Mock the network with MSW 3, not `fetch` internals.** Use `http.get(…)` and `HttpResponse.json(…)`. Call `server.listen()` in `beforeAll`, `server.resetHandlers()` in `afterEach` and `server.close()` in `afterAll`. MSW 3 renamed `onUnhandledRequest` to `onUnhandledFrame`. It no longer patches timers.
25. **Type mocks without casts.** Write `vi.fn<Repo['save']>()` for each member and check the object with `satisfies Repo`. For a partial mock, cast through `unknown`. Never cast with `as Repo`. Test behaviour, not private methods or internal state.
