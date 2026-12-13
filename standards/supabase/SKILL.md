---
name: supabase
description: Supabase platform standards — table grants and Row-Level Security, publishable and secret key boundaries (legacy anon/service_role retire early 2027), Postgres and Edge functions, Storage, Realtime, and the CLI v3 migration workflow. Use when working with RLS policies, grants, Supabase clients, Edge Functions, or supabase/ migrations. Loads alongside the database (Postgres) domain.
metadata:
  targets: "Supabase platform (Dec 2026) · CLI v3 · supabase-js 2 · @supabase/server 1 · publishable/secret API keys"
  last_reviewed: 2026-12-14
  triggers:
    files:
      - 'supabase/config.toml'
      - 'supabase/config.jsonc'
      - 'supabase/migrations/*.sql'
      - 'supabase/schemas/**'
      - 'supabase/functions/**'
      - '**/supabase/**'
    keywords:
      - supabase
      - row level security
      - rls policy
      - auth.uid
      - publishable key
      - secret key
      - sb_publishable
      - sb_secret
      - service_role
      - anon key
      - apikey
      - edge function
      - withSupabase
      - getClaims
      - security definer
      - search_path
      - verify_jwt
      - realtime
      - storage bucket
---

# Supabase Standards

Supabase is Postgres underneath, so this domain co-loads with `database` (generic
Postgres) and the `auth` / `security` concerns. It owns **only the platform
contract**: grants and RLS, the key boundary, Postgres/Edge function security, and the
CLI migration workflow. Generic Postgres rules (types, constraints, indexing-in-general,
expand-contract, N+1, transactions) live in `database`; auth flows (JWT verification,
OAuth, password reset) live in `global/refs/auth.md` — this domain links to them
rather than restating them.

## Priority: P0 — Grants & Row-Level Security

- **A new `public` table gets no API access until you grant it — grant, enable RLS and
  write policies in the same migration that creates the table.** Since 2026-10-30 every
  Supabase project (new projects since 2026-05-30) no longer auto-grants new `public`
  tables to `anon`, `authenticated` or `service_role`; the API returns `42501`. Grant
  each role only the operations it needs. `service_role` needs its own grant: it
  bypasses RLS, not grants. Tables created before the cut-over keep their old grants.
  Signal: a `create table public.…` in `supabase/migrations` with no matching `grant`,
  no `enable row level security`, or no policy.
- **Never fix a `42501` with `grant all on all tables in schema public`** or by
  restoring the old `alter default privileges … grant all`. It re-opens every future
  table. Grant per table, per role, per operation.
  Signal: `grant all … in schema public` or `alter default privileges … to anon`.
- **RLS is OFF by default. Every table reachable through the API/PostgREST must
  `ENABLE ROW LEVEL SECURITY` in the same migration that creates it.** A table left
  unguarded behind a public key is a full data leak.
  Signal: a `create table` in `supabase/migrations` with no matching `alter table …
  enable row level security`.
- **Every policy names its role with `to`.** A policy with no `to` clause applies to
  `public`, which includes `anon` — signed-out callers. Write `to authenticated` (or
  `to anon` when that is the intent).
  Signal: a `create policy` with no `to` clause.
- **RLS-on denies by default — write an explicit policy per operation
  (`select`/`insert`/`update`/`delete`).** Don't rely on one `for all` policy where
  operations need different predicates.
  Signal: a table with RLS enabled and no policy, or a blanket `for all using (true)`.
- **Use `as restrictive` for a condition that must always hold** (for example MFA
  `aal2`). Restrictive policies are ANDed with the permissive ones, so a later
  permissive policy cannot bypass them.
  Signal: an MFA or other must-hold check written as a permissive policy.
- **Pair every `UPDATE`/`DELETE` policy with a `SELECT` policy.** Postgres must read
  the existing row to evaluate the `USING` clause; without `SELECT` the row is
  invisible and the write silently affects nothing.
  Signal: an `update`/`delete` policy on a table with no `select` policy.
- **Use `WITH CHECK` on `INSERT`/`UPDATE`** so a user can't write a row they couldn't
  own or read (e.g. inserting someone else's `user_id`).
  Signal: an `insert`/`update` policy with `using` but no `with check`.
- **Wrap auth calls as `(select auth.uid())` / `(select auth.jwt())` in policy
  predicates** so the planner caches the result per-statement instead of
  re-evaluating per row.
  Signal: a bare `auth.uid()` in a policy on a table that gets scanned.
- **Never base a policy on `auth.jwt() -> 'user_metadata'`** — `user_metadata` is
  editable by the authenticated user. Use `app_metadata` (server-controlled) or a
  roles table joined via a `security definer` helper.
  Signal: a policy reading `user_metadata` for an authorization decision.
- **Index every column referenced in an RLS predicate** (`user_id`, `tenant_id`, …).
  RLS turns these into per-query filters; an unindexed predicate column is a full
  scan on every request. (Sharpens the `database` indexing rule.)
  Signal: an RLS predicate column absent from any index.

## Priority: P0 — Keys & Client Boundary

- **New code uses publishable (`sb_publishable_...`) and secret (`sb_secret_...`)
  keys. Never add a legacy `anon` or `service_role` key.** Supabase retires the
  legacy keys in early 2027 (no fixed date yet). Existing legacy keys keep working
  until then; migrate them, don't copy them. Public clients are only safe when grants
  and RLS protect every exposed table for the `anon` / `authenticated` roles.
  Signal: a new `SUPABASE_ANON_KEY` / `SUPABASE_SERVICE_ROLE_KEY` reference, or an
  `eyJ…` key string; a public client used against a table with RLS disabled.
- **Secret keys (`sb_secret_...`) and legacy `service_role` keys bypass RLS —
  backend / Edge Functions only.** Never ship them to a browser or mobile bundle,
  never put them in a client-public env (`NEXT_PUBLIC_*`, `EXPO_PUBLIC_*`, `VITE_*`),
  and never pass them in URLs or query params. Supabase rejects a secret key sent from
  a browser `User-Agent`, but that is not a safeguard: the key still works from any
  other tool. A leaked secret key is root on the database.
  Signal: `sb_secret`, `SUPABASE_SECRET_KEY`, `SUPABASE_SECRET_KEYS`, `service_role`,
  or `SUPABASE_SERVICE_ROLE_KEY` referenced in client-bundled code, a public-prefixed
  env var, a URL/query param, or unsanitized logs.
- **A user-session client and an admin client are separate instances.** A client
  carrying a user session sends the user JWT (RLS applies); do not attach a user
  session to the admin client, and the user session must not override the admin API
  key. In SSR, build a dedicated admin client from a secret key.
  Signal: one shared client mixing a user session with `sb_secret` / `service_role`.

## Priority: P0 — Postgres & Edge Functions

- **Prefer `SECURITY INVOKER` (the default) for Postgres functions.** If a function
  must be `SECURITY DEFINER`, set `search_path = ''`, schema-qualify every relation
  (`public.table`), and never create it in an API-exposed schema.
  Signal: `security definer` with no `set search_path = ''`, or such a function in an
  exposed schema.
- **Edge Functions are publicly invokable by default — authenticate every request with
  `withSupabase({ auth })` from `npm:@supabase/server@1`.** Use `auth: 'user'` for
  user calls and keep `verify_jwt = true`. Use `auth: 'secret'` (or `'secret:<name>'`)
  for service calls and set `verify_jwt = false`, because the platform check only
  understands legacy JWT keys. Use `auth: 'none'` only for webhooks that verify the
  provider signature in code. Publishable/secret keys go in the `apikey` header, never
  as `Authorization: Bearer ...`.
  Signal: an Edge Function reading data with no `withSupabase` / signature / auth
  check; a publishable or secret key sent as a bearer token; a literal key in source.
- **An admin client in a function filters by the verified caller.** `ctx.supabaseAdmin`
  bypasses RLS: scope every query to `ctx.userClaims.id`, never to an ID from the
  request body on a user-facing path — or use the RLS-scoped `ctx.supabase`.
  Signal: `supabaseAdmin` queried with an ID read from `req.json()` or query params.
- **Verify the caller with `getClaims()`; use `getUser()` only when a revoked session
  matters.** `getClaims()` checks the JWT signature and expiry (locally, with
  asymmetric signing keys). It does not see a session revoked on another device.
  Signal: `getUser()` on every request with no revocation reason, or `getSession()`
  used to authorize.
- **Compare keys and secrets in constant time.** Prefer `withSupabase`, which does the
  check. A hand-written check hashes both values with SHA-256 and compares with
  `timingSafeEqual` from `jsr:@std/crypto/timing-safe-equal`. Never use `===`.
  Signal: an `apikey`, token or signature compared with `===` / `!==`.
- **Treat Postgres as a pooled remote from Edge Functions** — use the connection
  pooler / serverless-friendly client; don't open a fresh direct connection per
  invocation.
  Signal: a `new Pool` / direct-connect per request in a function.

## Priority: P1 — Migrations & Workflow

- **All schema, grant and RLS changes go through Supabase CLI migrations in
  `supabase/migrations`, version-controlled** — never schema-edit only in the
  dashboard (silent drift). Write grants and RLS policies as explicit SQL;
  ORM-generated migrations don't capture them. With declarative schemas
  (`supabase/schemas/`), generate migrations with `supabase db schema declarative sync`.
  Signal: a dashboard-only schema change with no migration file.
- **CLI v3: `supabase db push` targets the local database by default.** Push to the
  hosted project with `--remote`; in CI write `supabase db push --yes --remote`, or it
  fails unattended. `--linked`, `--project-ref` and `--db-url` are deprecated and
  removed in v4.
  Signal: a bare `supabase db push` meant for production, or `--linked` in new scripts.
- **Storage buckets are private by default; gate access with storage RLS policies.**
  Signal: a `public = true` bucket holding user/private data.
- **P1 (design):** enable Realtime per-table deliberately, and remember RLS applies to
  Realtime too — a `postgres_changes` subscription only emits rows the subscriber can
  read.

## Anti-Patterns

- `create table public.…` with no per-role `grant`, or `grant all … in schema public`
- Table exposed with RLS disabled
- `create policy` with no `to` clause (applies to `anon`)
- RLS on with no policy, or a blanket `for all using (true)`
- MFA or other must-hold check written as a permissive policy
- `update`/`delete` policy without a `select` policy
- `insert`/`update` policy without `with check`
- bare `auth.uid()` per-row in a policy
- policy keyed on `user_metadata` for authorization
- unindexed RLS predicate column
- new code adding a legacy `anon` / `service_role` key
- `sb_secret` / `service_role` key in a client bundle, public-prefixed env var, URL, or log
- user session attached to the admin client
- `security definer` with no `search_path = ''`, or in an exposed schema
- Edge Function with no `withSupabase` / signature check, or `verify_jwt` mismatched to the auth mode
- `supabaseAdmin` query keyed on an ID from the request body
- key or signature compared with `===`
- hardcoded secrets in Edge Function source
- dashboard-only schema edits (drift)
- bare `supabase db push` or `--linked` in a production or CI script
- public storage buckets holding private data

## References

Load only what the task requires:

- [rls](refs/rls.md) — per-role table grants, enable-RLS migration pattern, `to` role on every policy, restrictive policies, per-operation policies, `SELECT`+`UPDATE` pairing, `WITH CHECK`, `(select auth.uid())` wrapping, `app_metadata` vs `user_metadata`, indexing predicate columns
- [keys-and-clients](refs/keys-and-clients.md) — publishable vs secret keys, legacy key retirement, browser/mobile boundary, SSR admin-client separation, public-env pitfalls
- [database-functions](refs/database-functions.md) — `SECURITY INVOKER` default, `SECURITY DEFINER` + `search_path = ''` + schema qualification, exposed-schema rule, `auth.uid()` in helpers
- [edge-functions](refs/edge-functions.md) — `withSupabase` auth modes, `verify_jwt`, `getClaims` vs `getUser`, admin-client scoping, constant-time compares, project secrets, connection pooling
- [migrations](refs/migrations.md) — CLI v3 workflow (`--remote`, `--yes`), declarative schemas, grants and RLS as SQL, dashboard drift, storage and Realtime policies
- [checklist](refs/checklist.md) — pre-deploy review checklist
