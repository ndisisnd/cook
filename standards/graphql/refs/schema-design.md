---
last_reviewed: 2026-12-16
---

# Schema design

Use this ref when designing connections and cursors, choosing an error pattern, or deprecating fields. The core schema rules (nullability, scalars, mutation shape, breaking changes) are in `SKILL.md`.

## Major — Connections and cursors

```graphql
type Query {
  users(first: Int, after: String, last: Int, before: String, filter: UserFilterInput): UserConnection!
}
type UserConnection { edges: [UserEdge!]!  pageInfo: PageInfo!  totalCount: Int }
type UserEdge { node: User!  cursor: String! }
```

- **Encode the sort key plus a unique tie-breaker in each cursor, and compare them as a row.** For `ORDER BY created_at DESC, id DESC` the cursor holds both values and the next page uses `WHERE (created_at, id) < ($1, $2)`; `WHERE id > cursor` is only correct when the list is sorted by `id`. Never page with `OFFSET`, which slows down as pages grow and skips or repeats rows under concurrent inserts.
- **Keep cursors opaque** (base64 of the sort values), so clients never parse them or depend on raw database IDs or offsets.
- **Return the connection type from the start**, even before pagination exists, so `first` and `after` can be added later without a breaking change. Cap `first` on the server.
- **Make `totalCount` optional and nullable**: it is not part of the Relay spec and counting is expensive, so add it only when a screen needs it.

## Major — Errors

- **Pick one error pattern per schema and apply it everywhere.** Either payloads with `userErrors { field message code }`, or result unions (`union CreateOrderResult = Order | ValidationError`) that clients discriminate with `__typename`. Put only expected, actionable failures in the schema; never throw validation errors as top-level GraphQL errors instead of `userErrors`.

## Major — Deprecation workflow

1. Add the replacement field (or type).
2. Mark the old field `@deprecated(reason: "Use displayName.")` with a migration instruction; arguments, input fields and enum values can be deprecated the same way.
3. Track field-level usage in production (log `operationName` and the deprecated fields each request uses), or use a schema registry's usage data, and remove the field only at zero use.
