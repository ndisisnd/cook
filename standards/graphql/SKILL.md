---
name: graphql
description: GraphQL schema design standards and resolver conventions. Use when writing or reviewing any GraphQL schema, resolver, server setup or operation — authorization, nullability, DataLoader batching, operation limits, schema evolution, inputs and payloads.
metadata:
  targets: "GraphQL spec September 2025 · graphql-js 17.1 (16.x still common) · Apollo Server 6 · graphql-eslint 5 · GraphQL Armor 3.2 · DataLoader 2.2"
  last_reviewed: 2026-12-16
  triggers:
    files:
      - '**/*.graphql'
      - '**/*.gql'
      - '**/resolvers/**/*.ts'
      - '**/resolvers/**/*.js'
      - '**/typeDefs.ts'
      - '**/typeDefs.js'
    keywords:
      - graphql
      - resolver
      - mutation
      - query
      - subscription
      - schema
      - type def
      - SDL
      - gql
      - Apollo
      - DataLoader
---

# GraphQL

This shelf covers GraphQL schemas, resolvers, server setup and client operations. REST and general API design live in `global/refs/api-design.md`; TypeScript and Node.js rules live in their own shelves.

## Tools first

Run graphql-eslint (`schema-recommended` on the schema, `operations-recommended` on client operations) and `graphql-inspector diff --fail-on-breaking` against the deployed schema in CI; fix everything they report before reading on. They check naming, descriptions, deprecation reasons, mutation input shape, `id` selection and breaking changes. They do not check authorization, batching, nullability judgment or operation limits, so the rules below still apply. Setup: `refs/tooling.md`.

## Critical — Authorization and per-request state

- **Authorize every object lookup, not only the root field.** `Query.order(id)`, `node(id)`, nested fields and every mutation must go through a service or model layer that checks the viewer against that specific object (`OrderService.findForViewer(id, viewer)`); never load by ID straight from the database in a resolver. For role rules on whole fields, use a schema directive (`@auth(requires: ADMIN)`) applied by a transformer that wraps every resolver, never an `if (!context.user)` copied into each one. Encoding IDs (base64 global IDs) is not protection: enumeration is stopped only by these checks.
- **Report a forbidden object exactly like a missing one.** Return `null` from a query for a not-found or unauthorised resource, and a `NOT_FOUND` user error from a mutation; never a detailed permission error that reveals whether the resource exists, which is an information disclosure. Only a missing or invalid session, or a role the whole operation requires, is a top-level error with `extensions.code` (`UNAUTHENTICATED`, `FORBIDDEN`).
- **Build per-request state in `context`.** Create the context for each request with the fully hydrated viewer (not a raw token) and new DataLoader instances. Never keep the user or a loader in a module-level variable: a shared loader cache serves one user's data to another.

## Critical — Operation limits

- **Reject expensive operations before execution.** On any publicly accessible endpoint, set a query depth limit (5–7 covers real clients; apply a stricter limit such as 3 to nested list fields, because list nesting makes data grow exponentially), a cost (complexity) limit (cost analysis catches shallow but wide queries that depth limiting misses), and caps on aliases, tokens and operations per batch request. graphql-js has no built-in depth limit. Use `@escape.tech/graphql-armor` (Yoga, Envelop, Apollo Server 4 and 5) or equivalent validation rules; `graphql-depth-limit` and `graphql-cost-analysis` are unmaintained. Depth: `refs/security.md`.

## Critical — Data correctness

- **Mark a field non-null only when the server can guarantee a value.** A `null` in a non-null field propagates up and wipes out the nearest nullable parent, so a field backed by another service, a permission check or a lookup that can miss must be nullable. Mutation payload fields (`user`, `order`) are nullable because the mutation can fail. List and element nullability are separate; a list of entities is usually `[User!]!`, not `[User]`.
- **Batch functions return one result per key, in key order.** DataLoader pairs `result[i]` with `keys[i]`, so returning rows in database order silently gives users the wrong records. Map rows back to keys (`keys.map((k) => byId.get(k) ?? null)`) and return `null` or an `Error` for a missing key, never a shorter array.
- **Fetch every foreign-key field through a DataLoader.** A direct database call in `Post.author` runs once per post (N+1) and still passes small tests. When a list query has already fetched the entities, `.prime(key, value)` the loader with them. `.loadMany()` batches just like `.load()` but returns an `Error` in place of each failed key, so check every result.

## Critical — Schema evolution

- **Never remove or rename a field in one step.** Add the replacement, mark the old field `@deprecated(reason: "Use displayName.")`, monitor its usage per operation in production during the deprecation period, and remove it only when usage reaches zero. A shipped mobile app keeps sending old operations for months.
- **Know which changes break clients.** Breaking: removing or renaming a field, changing a field's type, adding a required argument or input field, making an argument or input field required, and making an output field nullable. Safe: adding a field, a type or a nullable argument, and making an output field non-null. A new enum value is safe for the schema but can break exhaustive client switches. `graphql-inspector diff` classifies each change.

## Major — Schema shape

- **Use custom scalars for domain values** (`DateTime`, `Date`, `URL`, `EmailAddress`, `JSON`), not `String`, so the server validates them and generated client types say what they hold. Never use `Float` for money; use an integer of minor units or a `Money` type with a decimal string and a currency.
- **Every mutation takes one `input` argument and returns a payload type**, never inline scalar arguments, a bare entity or `Boolean` (which has no way to include error details). Adding a field to an input or payload type does not break clients; adding an argument does. Expected failures (validation, not found) go in the payload's `userErrors`; unexpected failures are top-level errors.
- **Use a `@oneOf` input object when exactly one field may be set** (find a user by `id` or by `email`) instead of several nullable arguments checked by hand.
- **Return a connection for lists that can grow.** A list that can grow returns a Relay connection (`edges`, `pageInfo`, `first`/`after`), never a raw array or `page`/`offset` arguments, because large lists without pagination become unbounded queries; only a small, bounded list may stay `[Item!]!`. Depth: `refs/schema-design.md`.
- **Keep resolvers thin.** A resolver passes arguments and context to a service or model layer that holds data access and business logic.

## Major — Production server

- **Turn introspection off in production for APIs that serve only your own clients, and hide field suggestions** ("Did you mean …?"); keep introspection on in development and staging for tooling. Apollo Server turns introspection off when `NODE_ENV=production` unless the code sets `introspection: true`; hide suggestions with `validationOptions: { hideSuggestions: true }` on Apollo Server 6 (`hideSchemaDetailsFromClientErrors: true` on 4.11 and 5).
- **Keep stack traces and internals out of production responses.** Apollo Server omits stack traces when `NODE_ENV=production`; never set `includeStacktraceInErrorResponses: true` there, and audit the schema for fields that expose internal service names, hostnames or file paths.
- **Only a trusted-documents safelist blocks arbitrary operations.** Automatic persisted queries (APQ) are a cache and accept any operation a client sends, so they are not a security control. For an API that serves only your own clients, register each build's operations and reject unknown ones in production; Apollo Server has no built-in safelist. Depth: `refs/security.md`.
- **Request `id` on every entity in client operations** so normalized caches (Apollo Client, Relay, urql Graphcache) can merge them; graphql-eslint `require-selections` enforces this. Serve cacheable queries over GET with a `Cache-Control` header (never `public` for per-user data); mutations stay POST.
