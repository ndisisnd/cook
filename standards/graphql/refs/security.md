---
last_reviewed: 2026-12-16
---

# Security

Use this ref when configuring operation limits, rate limiting, introspection or trusted documents. Authorization, the limits rule itself, introspection defaults and stack traces are in `SKILL.md`.

## Major — Limits in practice

```ts
import { ApolloArmor } from "@escape.tech/graphql-armor";
const armor = new ApolloArmor({
  maxDepth: { n: 7 }, costLimit: { maxCost: 5000 }, maxAliases: { n: 15 },
  maxTokens: { n: 1000 }, maxDirectives: { n: 50 }, blockFieldSuggestion: { enabled: true },
});
const server = new ApolloServer({ typeDefs, resolvers, ...armor.protect() });
```

Armor 3.2 supports Apollo Server 4 and 5 (graphql-js 16). On Apollo Server 6, until Armor adds support, set `maxRecursiveSelections`, the parser's `maxLexicalTokens` and custom depth and cost validation rules.

- **Set the cost budget from measured load; 1,000–5,000 points is a typical range.** Cost analysis runs before execution, so a rejected query never reaches the database. Expose the estimated cost in the response `extensions` during development so client authors can tune their queries.
- **Apply rate limits per user/token, not per IP, and by cost, not by HTTP request.** Deduct each operation's estimated cost from the caller's budget rather than counting one per request, and cap the number of operations in a batch request (for example 10), because one HTTP request can carry many operations.

## Major — Introspection and trusted documents

- **When third parties need the schema, publish it through a developer portal or schema registry** rather than enabling introspection on the production endpoint, or allow introspection only for authenticated users with a specific role.
- **Enforce trusted documents in production, not only in development.** Extract each client build's operations into a manifest (`@apollo/generate-persisted-query-manifest`, or graphql-codegen's client preset with `persistedDocuments`), register it, and have the router or server reject any operation not in it: GraphOS Router with `safelist.enabled` and APQ turned off, or Yoga's `usePersistedOperations` with `allowArbitraryOperations` left off.
