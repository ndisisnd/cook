---
last_reviewed: 2026-12-15
---

# TypeScript Testing Patterns

Examples use Vitest (default for new projects). Jest equivalents: `jest.fn` and `jest.mocked` from `@jest/globals`.

## Type-Safe Mocking

Type each mock function with the member it replaces, then check the object with `satisfies`. A missing or mistyped member fails at compile time, with no cast:

```typescript
const mockRepo = {
  findById: vi.fn<UserRepository['findById']>(),
  save:     vi.fn<UserRepository['save']>(),
} satisfies UserRepository;
```

- Partial mock: cast through `unknown` (`as unknown as T`) — never `as T` directly, which hides real incompatibilities.
- Module mocks: wrap with `vi.mocked(fn)` for typed mock methods.
- Async: `mockResolvedValue` / `mockRejectedValue`; always `await expect(...).rejects.toThrow(...)`.

## Organising Tests

- Co-locate tests with source (`user.service.test.ts`); the runner config in `refs/tooling.md` matches `src/**/*.test.ts`.
- Reset your own mutable state (fixtures, in-memory stores) in `beforeEach`; never share it across tests.
- Mock call history needs no manual reset: Vitest 5 clears it before every test (`clearMocks` defaults to `true`; on Vitest 4 or Jest, set `clearMocks: true` in the config). Set return values in the test or in `beforeEach`. Assert on calls made inside the test: calls recorded in `beforeAll` or a setup file are wiped before each test.
- Name tests as observable behaviour: `'returns null when user not found'`.
- Read the implementation before writing mocks; mock what the code actually calls.
- Import error message constants from the source; never hardcode message strings in assertions.
- Type fixtures with the domain type, `satisfies`, or the source `as const` object (`Status.Active`); never cast with `as T`.

## Anti-Patterns

- Testing private methods or internal state
- Shared mutable state without a `beforeEach` reset (order-dependent tests)
- `vi.clearAllMocks()` in `beforeEach` on Vitest 5 (the config already does it)
- Un-awaited `expect(...).rejects` / `.resolves`
