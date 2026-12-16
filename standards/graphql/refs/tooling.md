---
last_reviewed: 2026-12-17
---

# Tooling and tests

Use this ref when setting up graphql-eslint, graphql-inspector, a schema registry or codegen, or when writing resolver and DataLoader tests.

## Major — The GraphQL kit

Copy this as `eslint.config.js`, point `schema` and `operations` at your files, and add `eslint@^10.17.0`, `graphql@^17.1.0`, `@graphql-eslint/eslint-plugin@^5.0.0` and `@graphql-inspector/cli@^8.0.1` (versions at the time of `last_reviewed`):

```js
import graphql from '@graphql-eslint/eslint-plugin';
import { defineConfig } from 'eslint/config';

const schema = 'schema/**/*.graphql';
const operations = 'operations/**/*.graphql';

export default defineConfig([
  {
    files: ['**/*.graphql'],
    languageOptions: { parser: graphql.parser, parserOptions: { graphQLConfig: { schema, documents: operations } } },
    plugins: { '@graphql-eslint': graphql },
  },
  {
    files: [schema],
    rules: {
      ...graphql.configs['flat/schema-recommended'].rules,
      '@graphql-eslint/input-name': ['error', { checkInputType: true, caseSensitiveInputType: false }],
      '@graphql-eslint/no-scalar-result-type-on-mutation': 'error',
      '@graphql-eslint/strict-id-in-types': ['error', { exceptions: { suffixes: ['Payload', 'Connection', 'Edge'], types: ['PageInfo'] } }],
    },
  },
  // Includes require-selections (request `id`) and selection-set-depth (max 7).
  { files: [operations], rules: graphql.configs['flat/operations-recommended'].rules },
]);
```

- **Run `eslint --max-warnings 0 .` on every schema and operation file.** `require-id-when-available` was renamed `require-selections`, and ESLint fails on the old name. The kit's proof lives in the cook repo at `kits/graphql/` (`node kits/graphql/check.mjs`).
- **Block breaking changes in CI with `graphql-inspector diff 'git:origin/main:schema.graphql' schema.graphql`.** It exits non-zero on any breaking change by default; the CLI has no `--fail-on-breaking` flag and silently ignores it. When a schema registry is used (Apollo GraphOS, Hive), enable its schema checks too, since they test the change against operations clients actually send.
- **Name aliases in `camelCase` and mutation payload types `<MutationName>Payload` (`CreateUserPayload`);** no lint rule checks these two.
- **Run codegen in CI and fail when generated files are out of date** (`graphql-codegen && git diff --exit-code src/generated/`). Commit the generated types so reviewers see the type impact of a schema change, and use `preset: "client"` for client code.

## Major — Tests

- **Test each batch function directly** with rows returned out of order and a missing key: the result must follow key order, with `null` for the missing key, from a single database call.
- **Test mutation failure paths, not only the happy path.** Assert that `userErrors` is filled and the entity is `null` on failure (otherwise mutations with partial failures silently pass), and that `errors` is `undefined` on success, because a response can carry both `data` and `errors`.
