---
last_reviewed: 2026-12-16
---

# TypeScript Testing Patterns

Examples use Vitest (default for new projects). Jest equivalents: `jest.fn` and `jest.mocked` from `@jest/globals`.

## Major — Typed mocks and fixtures

- **Type each mock with the member it replaces and check the object with `satisfies`**, so a missing or mistyped member fails at compile time: `findById: vi.fn<UserRepository['findById']>()`. For a partial mock, cast through `unknown` (`as unknown as T`), never `as T` directly, which hides real incompatibilities.
- **Type fixtures with the domain type, `satisfies`, or the source `as const` object (`Status.Active`); never cast with `as T`.**
- **Async: `mockResolvedValue` / `mockRejectedValue`; always `await expect(...).rejects.toThrow(...)`.**
- **Await every `expect(...).rejects` / `.resolves`.**
  An un-awaited one passes before the assertion runs.
- **Never test private methods or internal state.**
  Test through the public API.
- **Mock call history needs no manual reset:** Vitest 5 clears it before every test (`clearMocks` defaults to `true`; on Vitest 4 or Jest, set `clearMocks: true` in the config), so do not add `vi.clearAllMocks()`. Also set `restoreMocks: true` and `unstubGlobals: true`. Assert on calls made inside the test, because calls recorded in `beforeAll` or a setup file are wiped first.
