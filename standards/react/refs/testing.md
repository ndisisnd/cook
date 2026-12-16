---
last_reviewed: 2026-12-16
---
# React Testing

Rules for Testing Library and MSW tests (`@testing-library/react` 16, `user-event` 14, MSW 3). With the web stack, `eslint-plugin-testing-library` and the stack's `fireEvent` import ban check the query rules too.

## Major — Testing Library

- **Call `userEvent.setup()` before `render`, then `await user.click(...)` or `await user.type(...)`.** Do not use `fireEvent` or the sync v13 API. Query by role first; `getByTestId` is the last resort.
- **Use `findBy*` for elements that appear later.** Use `waitFor` only for non-DOM assertions, and keep side effects out of it because it can run the callback many times.
- **Use `queryBy*` only to assert absence.** Use `getBy*` for anything that must exist.
- **Do not wrap Testing Library calls in a manual `act()`.** Use it only for code Testing Library cannot observe.
- **Put repeated providers in one `renderWithProviders(ui)` helper** that passes a `wrapper` to `render`, and create a fresh `QueryClient` per test with `retry: false`.

## Major — network mocking with MSW

- **Mock every network call with MSW. Never hit real APIs.**
- **Run the MSW lifecycle:** `server.listen()` in `beforeAll`, `server.resetHandlers()` in `afterEach`, `server.close()` in `afterAll`, and `server.use(...)` for per-test overrides.
- **MSW 3 renamed the option to `onUnhandledFrame` (it was `onUnhandledRequest`).** It no longer patches `setTimeout`, so advance fake timers yourself. `msw/native` is gone; use `@msw/react-native`. Cookies are no longer managed in Node; use the `cookies` resolver argument.
