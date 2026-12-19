---
name: cook-web
description: Rules for TypeScript + React + Vite + Vitest + Playwright web code that the stack's tsc and ESLint config cannot check. Use when writing, reviewing or testing code in a project that uses the cook web stack.
targets: "TypeScript 7.0 · React 19.3 · Vite 8 · Vitest 5 · ESLint 10 + typescript-eslint 8 · MSW 3 · Playwright 1.66"
last_reviewed: 2026-12-17
---

# cook web stack

`tsc --noEmit` and ESLint already enforce the mechanical rules, and each lint message says what to do instead. Fix what they report. Do not suppress it.
This file holds only rules that a tool cannot check: version changes since 2025, and judgment calls.

## Code

1. **Keep the TypeScript alias.** `tsc` is TypeScript 7 (package `@typescript/native`). The `typescript` package name points to `@typescript/typescript6`, because typescript-eslint 8 needs the TypeScript 6 API (its peer range stops below 6.1). Keep the alias until typescript-eslint accepts TypeScript 7. Do not "fix" it.
2. **`types` is empty by default.** Global types load only when listed in `tsconfig.json` `types`. The stack lists `vite/client`. Add `node` only for code that runs in Node, never to silence a browser file.
3. **Parse data at the boundary.** Values from `fetch`, `JSON.parse`, storage, URL params, `postMessage` and env are `unknown`. Validate them with the project's schema library or a type guard before use.
4. **React Compiler memoizes.** When the compiler is on, do not add new `useMemo`, `useCallback` or `memo`. Keep the existing ones unless tests and profiling show that removal is safe.
5. **`useEffect` only syncs with external systems.** Put event logic in the event handler. Fetch data through the project's data library or route loader, not a raw effect. Subscribe to an external store with `useSyncExternalStore`, with `subscribe` at module scope.
6. **Guard async work you cannot abort.** In an effect, set an `ignore` flag in the cleanup and check it before you set state.
7. **`useEffectEvent` (stable since React 19.2)** gives an effect the latest props without re-running it. Never use it to skip a real dependency.
8. **Use React 19 form APIs for mutations.** Use `<form action={fn}>`, `useActionState` for result and pending state, `useFormStatus` in a child, and `useOptimistic`. Create a promise for `use()` outside render, never in the component body.
9. **Sanitize before `dangerouslySetInnerHTML`.** The lint rule bans it. If HTML must render, sanitize it with DOMPurify, then add `// eslint-disable-next-line @eslint-react/dom-no-dangerously-set-innerhtml -- sanitized by DOMPurify`.
10. **Allow only `http:` and `https:` URLs from data.** Lint catches only literal `javascript:` URLs. Check the protocol of any URL from data before you use it in `href`, `src`, `location` or `window.open`. Never put data into CSS `url()` or style values.
11. **The server decides.** Client-side permission checks are for UX only. Every `VITE_*` variable is public, and session tokens belong in `HttpOnly` cookies.
12. **Check message origins.** In a `message` listener, compare `event.origin` with `===` against an allowlist before you read `event.data`.
13. **Make custom widgets accessible.** Lint checks labels, keyboard handlers and ARIA. It cannot check these: dialogs, menus and tabs need focus management, or use an accessible primitive. Never remove the focus outline without a `:focus-visible` style. Size text in `rem` and never disable zoom. Respect `prefers-reduced-motion`. Never show state by colour alone.

## Tests

14. **Merge the Vite config when one exists.** A separate `vitest.config.ts` ignores the plugins and aliases in `vite.config.ts`. Use `mergeConfig(viteConfig, defineConfig({ test: … }))` from `vitest/config`.
15. **Test what the user sees.** Query with `getByRole(…, { name })` first, then `getByLabelText`, then `getByText`. Use `getByTestId` last. With fake timers, pass `advanceTimers: vi.advanceTimersByTime` to `userEvent.setup()`.
16. **Mock the network with MSW 3.** Use `http.get(…)` and `HttpResponse.json(…)`. Call `server.listen()` in `beforeAll`, `server.resetHandlers()` in `afterEach` and `server.close()` in `afterAll`. MSW 3 renamed `onUnhandledRequest` to `onUnhandledFrame`.
17. **Type mocks without casts.** Write `vi.fn<Repo['save']>()` and check the mock object with `satisfies`. Cast through `unknown` only for a partial mock. Test behaviour, not private methods or internal state.
18. **Put browser tests in `e2e/*.spec.ts`.** `playwright test` starts the Vite dev server itself, on port 4199, when the project uses cook's `playwright.config.ts`. A project that kept its own config needs `testDir` to cover `e2e/`, a `webServer` and a `baseURL`. A project that kept its own `tsconfig.json` needs `e2e` in `include`, or lint fails on these files. Use them for a feature's main journey, and Vitest for the rest. Keep Vitest's `include` on `src/`, or it runs these files too. Install the browser once with `npx playwright install --only-shell chromium`.
19. **Act like a user in the browser.** Find elements by role or label, click them, and check the result with `await expect(…)`, which waits. Never use `waitForTimeout`, `click({ force: true })` or `evaluate` to get past a covered or missing button: that is the fault the test is there to find.
