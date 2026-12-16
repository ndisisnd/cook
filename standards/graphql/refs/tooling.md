---
last_reviewed: 2026-12-16
---

# Tooling and tests

Use this ref when setting up graphql-eslint, graphql-inspector, a schema registry or codegen, or when writing resolver and DataLoader tests.

## Major — Lint and schema checks

```js
// eslint.config.js
import graphql from "@graphql-eslint/eslint-plugin";
export default [
  { files: ["**/*.graphql"], languageOptions: { parser: graphql.parser }, plugins: { "@graphql-eslint": graphql },
    rules: {
      ...graphql.configs["flat/schema-recommended"].rules,
      "@graphql-eslint/input-name": ["error", { checkInputType: true }],
      "@graphql-eslint/no-scalar-result-type-on-mutation": "error",
      "@graphql-eslint/require-selections": "error",
      "@graphql-eslint/selection-set-depth": ["error", { maxDepth: 7 }],
    } },
];
```

- **Lint every schema and operation file with graphql-eslint** (`flat/schema-recommended` on the schema, `flat/operations-recommended` on client operations); without it, naming violations and missing descriptions pile up. `require-id-when-available` was renamed `require-selections`, and ESLint fails on the old name. `schema-recommended` enforces this naming through `naming-convention`:

| Element | Convention |
|---|---|
| Types, interfaces, unions, enums (`UserProfile`) | `PascalCase` |
| Fields, arguments, variables, aliases (`createdAt`) | `camelCase` |
| Enum values (`IN_PROGRESS`) | `UPPER_CASE` |
| Input types (`CreateUserInput`) | `PascalCase` + `Input` suffix |
| Mutation payload types (`CreateUserPayload`) | `PascalCase` + `Payload` suffix |
| Directives (`@auth`) | `camelCase` |

- **Block breaking changes in CI**: `graphql-inspector diff 'git:origin/main:schema.graphql' schema.graphql --fail-on-breaking`. When a schema registry is used (Apollo GraphOS, Hive), enable its schema checks too, since they test the change against operations clients actually send.
- **Run codegen in CI and fail when generated files are out of date** (`graphql-codegen && git diff --exit-code src/generated/`). Commit the generated types so reviewers see the type impact of a schema change, and use `preset: "client"` for client code.

## Major — Tests

- **Test each batch function directly** with rows returned out of order and a missing key: the result must follow key order, with `null` for the missing key, from a single database call.
- **Test mutation failure paths, not only the happy path.** Assert that `userErrors` is filled and the entity is `null` on failure (otherwise mutations with partial failures silently pass), and that `errors` is `undefined` on success, because a response can carry both `data` and `errors`.
