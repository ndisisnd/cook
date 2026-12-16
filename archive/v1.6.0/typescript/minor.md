# typescript: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 15.

## `standards/typescript/SKILL.md`

- Explicit params and return types on all public declarations. Infer locals.  <!-- L11 -->
- Existing repo that upgrades from 5.x without strict: set `"strict": false` explicitly, then enable sub-flags one at a time (`strictNullChecks` → `noImplicitAny` → `strictFunctionTypes`) before removing the override.  <!-- L21 -->
- `readonly` on arrays and object properties. Use `as const` and `satisfies` for const assertions.  <!-- L40 -->
- Use brands only when structurally identical values such as IDs or units are easy to mix up across boundaries.  <!-- L45 -->
- Prefer named exports unless a framework or file convention requires a default export.  <!-- L68 -->
- A one-step strict flip on a large legacy repo  <!-- L96 -->

## `standards/typescript/refs/testing.md`

- Module mocks: wrap with `vi.mocked(fn)` for typed mock methods.  <!-- L18 -->
- Import error message constants from the source; never hardcode message strings in assertions.  <!-- L28 -->

## `standards/typescript/refs/tooling.md`

- Library: add `"declaration": true`, `"isolatedDeclarations": true`.  <!-- L35 -->
- `paths` does not affect emitted output. Prefer `package.json` `"imports"` (`#/…`), which Node.js and `tsc` both resolve.  <!-- L46 -->
- Library bundling: `tsdown` (tsup is unmaintained; `npx tsdown-migrate` converts configs).  <!-- L75 -->
- Coverage `provider: 'v8'`.  <!-- L82 -->
- Import `describe`/`it`/`expect`/`vi` from `vitest` in every test and add no global types to tsconfig. `globals: true` may stay on so Testing Library cleans up after each test; `"vitest/globals"` in `types` is only for tests that use the globals without importing them.  <!-- L83 -->
- Keep Jest where the repo uses it. Prefer `ts-jest` over Babel (Babel does not type-check).  <!-- L88 -->
- Import test APIs from `@jest/globals`. With `@types/jest`, match its major to Jest (`@types/jest@30` for Jest 30).  <!-- L89 -->
