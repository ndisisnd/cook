---
name: supabase
description: Supabase platform standards — table grants and Row-Level Security, publishable and secret key boundaries (legacy anon/service_role retire early 2027), Postgres and Edge functions, Storage, Realtime, and the CLI v3 migration workflow. Use when working with RLS policies, grants, Supabase clients, Edge Functions, or supabase/ migrations. Loads alongside the database (Postgres) domain.
metadata:
  targets: "Supabase platform (Dec 2026) · CLI v3.6 · supabase-js 2 · @supabase/server 1 · publishable/secret API keys · Postgres 15+"
  last_reviewed: 2026-12-16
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
      - security_invoker
      - search_path
      - verify_jwt
      - realtime
      - storage bucket
---

# Supabase Standards

This shelf covers the Supabase platform contract: grants and row-level security (RLS), the key boundary, Postgres and Edge Function security, and the CLI workflow. Generic Postgres rules live in `database`, and auth flows (JWT, OAuth, password reset) live in `global/refs/auth.md`.

## Tools first

Against a local stack with every migration applied (`supabase start`, then `supabase db reset`), run `supabase db advisors --type security --fail-on error` and `supabase db lint --fail-on error`, and fix everything they report. The advisors catch RLS left off, policies that read `user_metadata`, views that bypass RLS and mutable `search_path` on functions. They do not catch a policy with no `to` role or a write policy with no matching `SELECT` policy, so the rules below still apply. Setup and the RLS test template: `refs/tooling.md`.

## Critical — Grants and row-level security

- **Grant, enable RLS and write policies in the same migration that creates the table.** Since 2026-10-30 a new table in `public` gets no automatic grants for `anon`, `authenticated` or `service_role`, so the API answers `42501` until you grant it. Grant each role only the operations it needs, and remember that `service_role` needs its own grant: it bypasses RLS, not grants. RLS itself is still off by default, so a granted table without `enable row level security` is a full data leak.
- **Never fix a `42501` with `grant all on all tables in schema public`** or by restoring `alter default privileges … grant all`. Both re-open every future table. Grant per table, per role and per operation instead.
- **Every policy names its role with `to`.** A policy with no `to` clause applies to `public`, which includes `anon`, the signed-out caller. Write `to authenticated`, or `to anon` when signed-out access is the intent.
- **Write one policy per operation, and never leave a blanket `for all using (true)`.** Permissive policies are combined with OR, so one leftover open policy re-opens the whole table whatever the other policies say.
- **Give every `INSERT` policy a real `WITH CHECK`, and never write `with check (true)`.** An insert policy can only have `WITH CHECK`, and it is what stops a caller writing a row owned by someone else. On `UPDATE`, a missing `WITH CHECK` reuses `USING`, but write it explicitly so it pins the owner column and the advisor passes.
- **Create every view in an exposed schema `with (security_invoker = true)`.** Without it the view reads as its owner and bypasses RLS on the tables underneath, so every tenant's rows leak through it.
- **Never base a policy on `auth.jwt() -> 'user_metadata'`.** Users can edit their own `user_metadata`. Use `app_metadata`, which only the server can set, or a roles table read through a `security definer` helper (`refs/rls.md`).

## Critical — Keys and admin access

- **Keep secret keys (`sb_secret_...`) and legacy `service_role` keys on the server.** They bypass RLS, so a leaked one is root on the database. Never put them in a browser or mobile bundle, in a public env var (`NEXT_PUBLIC_*`, `EXPO_PUBLIC_*`, `VITE_*`), in a URL or in logs. Supabase rejecting a secret key from a browser user agent is not a safeguard.
- **Authenticate every Edge Function request with `withSupabase({ auth })` from `npm:@supabase/server@1`.** Edge Functions are publicly invokable by default. Use `auth: 'user'` with `verify_jwt = true` for user calls, and `auth: 'secret'` with `verify_jwt = false` for service calls. Use `auth: 'none'` only for webhooks that verify the provider's signature in code. The full mode table is in `refs/edge-functions.md`.
- **Scope every admin-client query to the verified caller.** `ctx.supabaseAdmin` and any secret-key client bypass RLS, so filter by `ctx.userClaims.id`, never by an ID taken from the request body or query string on a user-facing path. Prefer the RLS-scoped `ctx.supabase` where RLS should apply.

## Critical — Database functions

- **Prefer `SECURITY INVOKER`, which is the default.** When a function must be `SECURITY DEFINER`, set `search_path = ''`, schema-qualify every relation (`public.orders`), keep it out of API-exposed schemas, and in the same migration `revoke execute on function … from public, anon, authenticated` before granting it to the roles that need it. Postgres lets every role execute a new function, and Supabase keeps that default.

## Major — Policies

- **Pair every `UPDATE` and `DELETE` policy with a `SELECT` policy for the same rows.** Postgres must read the existing row before it can update or delete it, so without a `SELECT` policy the write silently matches nothing.
- **Use `as restrictive` for a condition that must always hold**, such as MFA (`aal2`) or a tenant check. Restrictive policies are combined with AND, so a later permissive policy cannot bypass them.
- **Wrap auth calls as `(select auth.uid())` and `(select auth.jwt())` in policy predicates.** The wrapper lets Postgres evaluate the call once per statement instead of once per row.
- **Index every column a policy filters on** (`user_id`, `tenant_id`, membership keys). The policy adds that filter to every query, so an unindexed column means a full scan on every request.

## Major — Clients and Edge Functions

- **New code uses publishable (`sb_publishable_...`) and secret (`sb_secret_...`) keys, never a legacy `anon` or `service_role` key.** The legacy keys retire in early 2027, with no fixed date yet. When you touch code that reads a legacy key, migrate it. A publishable key is only safe when grants and RLS protect every table it can reach.
- **Keep the user-session client and the admin client as separate instances.** A user-session client sends the user's JWT, so RLS applies. Never attach a user session to the admin client.
- **Verify the caller on the server with `getClaims()`, and never authorize from `getSession()`.** `getClaims()` checks the JWT signature and expiry. Call `getUser()` instead only where a session revoked on another device must be refused.
- **Compare keys and secrets in constant time.** Prefer `withSupabase`, which does the check for you. A hand-written check hashes both values with SHA-256 and compares them with `timingSafeEqual` from `jsr:@std/crypto/timing-safe-equal`, never with `===`.
- **Reach Postgres from an Edge Function through the Supabase client or the connection pooler.** Never open a new direct connection per invocation, because concurrent invocations exhaust the database's connection slots.

## Major — Workflow

- **Make every schema, grant and RLS change as a CLI migration in `supabase/migrations/`.** Dashboard-only edits drift from the repo, and ORM-generated migrations do not capture grants or policies, so write those as explicit SQL. With declarative schemas, generate the migration with `supabase db schema declarative sync`.
- **In CLI v3, `supabase db push` targets the local database.** Push to the hosted project with `--remote`, and in CI write `supabase db push --yes --remote`, or the run fails waiting for consent. Do not use `--linked`, `--project-ref` or `--db-url` in new scripts: they are deprecated and removed in v4.
- **Create storage buckets private and gate them with RLS policies on `storage.objects`.** A `public = true` bucket serves every object to anyone with the URL.
- **Add tables to Realtime deliberately, and do not treat Realtime delete events as authorized.** RLS filters `INSERT` and `UPDATE` events to rows the subscriber can read, but `DELETE` events reach every subscriber, carrying only the primary key when RLS is on.
