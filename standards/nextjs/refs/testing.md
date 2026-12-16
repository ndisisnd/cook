---
last_reviewed: 2026-12-16
---

# Testing

Next.js-specific test setup. The rule that `async` Server Components cannot be unit-tested lives in `SKILL.md`; generic Testing Library and MSW rules live in `react/refs/testing.md`.

## Major — runners and mocks

- **Unit and component tests use Vitest (new projects) or Jest via `next/jest` (existing stacks).** Vitest needs `@vitejs/plugin-react`, `jsdom`, `@testing-library/react`, `@testing-library/dom`, `vite-tsconfig-paths`, and `environment: 'jsdom'`. Vitest 5 needs Node 22 or later; use Node 26 LTS.
- **Test Server Actions as plain async functions.** Mock `next/cache` (`revalidatePath`, `updateTag`, `revalidateTag`) and `next/navigation` (`redirect`, `notFound`) at the module boundary. `redirect` and `notFound` throw, so assert the throw.
- **Mock the `next/navigation` hooks (`useRouter`, `usePathname`, `useSearchParams`) with `vi.mock`.** Mock `next/headers` (`cookies`, `headers`) as async functions, because they return promises in 16.
- **Mock the network with MSW 3** (ESM-only, Node 22 or later, option `onUnhandledFrame`). Server Component fetches run in the Node process, so only Playwright with a mock server, or MSW inside the Next server, covers them.

## Major — end-to-end

- **Run Playwright against a production build (`next build && next start`) or a `webServer` entry**; production behaviour differs from dev.
- **With Cache Components, assert instant navigation shells with `instant()` from `@next/playwright`.**
