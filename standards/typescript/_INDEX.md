<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# typescript Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **typescript** | `**/*.ts`, `**/*.tsx`, `tsconfig.json`, `eslint.config.*`, `jest.config.*`, `vitest.config.*` | type, interface, generics, ts enum, union, readonly, async, import, export, validate, sanitize, auth, token, secret, eslint, jest, vitest |
| typescript → tooling ref | `tsconfig.json`, `eslint.config.*`, `vitest.config.*`, `jest.config.*` | tsconfig, eslint, vitest, jest |
| typescript → testing ref | `**/*.test.{ts,tsx}`, `**/*.spec.{ts,tsx}`, `**/__tests__/**`, `content:vitest`, `content:jest`, `content:describe(` | test, tests, vitest, jest |
| typescript → cypress ref | `cypress.config.*`, `cypress.env.json`, `**/cypress/**`, `**/*.cy.{ts,tsx,js,jsx}` | cypress |
| typescript → security ref | — | validate, validation, sanitize, auth, token, jwt, secret, cookie, rbac |

Core refs (auto mode): global/error-handling

> Load matched skills: `<SKILLS>/typescript/SKILL.md`.
> Load `<SKILLS>/typescript/refs/tooling.md` for tsconfig, ESLint, the TypeScript 7 alias, Vitest config, build tools, or CI.
> Load `<SKILLS>/typescript/refs/testing.md` for writing, debugging, or reviewing tests.
> Load `<SKILLS>/typescript/refs/cypress.md` for Cypress tests, commands or config. On a Cypress-only task `cook_route.py` leaves the testing refs of this shelf and of react out: they cover other runners.
> Load `<SKILLS>/typescript/refs/security.md` for Zod validation, query-string parsing, role lookups, or regexes built from input.
