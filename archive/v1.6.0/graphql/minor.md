# graphql: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 13.

## `standards/graphql/SKILL.md`

- `data`, `result`, `response` as field names — too generic  <!-- L90 -->
- `type` or `I` prefixes on types and interfaces  <!-- L98 -->

## `standards/graphql/refs/conventions.md`

- `DON'T` prefix types with `I` for interfaces or `T` for types — GraphQL SDL already expresses this.  <!-- L20 -->
- `DON'T` use generic names (`data`, `result`, `response`) as field names — be specific.  <!-- L21 -->
- `DO` use `is`, `has`, or `can` prefixes for boolean fields: `isActive`, `hasPermission`, `canEdit`.  <!-- L22 -->

## `standards/graphql/refs/performance.md`

- Each loader should handle **one specific data access pattern**; don't combine unrelated fetches in one batch function.  <!-- L71 -->
- Use **persisted queries** to make GET-based caching practical — short hashes fit in a URL; full query strings do not.  <!-- L91 -->
- **Avoid `SELECT *`** in resolvers — resolve only the fields that were requested. Use the `info` argument to inspect the selection set if needed.  <!-- L135 -->
- **Cache at the resolver level** for expensive computations that don't vary per user (use `@cacheControl` directives with Apollo):  <!-- L137 -->
- `SELECT *` in resolvers regardless of which fields were requested  <!-- L155 -->

## `standards/graphql/refs/schema-design.md`

- `DON'T` model every possible server error as a union variant — only expected, actionable failure states belong in the schema.  <!-- L259 -->

## `standards/graphql/refs/security.md`

- Return a clear error when the limit is exceeded so clients can fix their queries; don't silently truncate.  <!-- L20 -->

## `standards/graphql/refs/tooling.md`

- Registering persisted queries in development but not in production — the protection only matters in production  <!-- L237 -->
