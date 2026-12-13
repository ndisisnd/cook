---
last_reviewed: 2026-12-14
---

# Supabase Pre-Deploy Checklist

Review gate for any change touching Supabase. Pairs with the SKILL's `Signal:`s — each
line is something a reviewer (or review mode) can confirm against the diff.

## Grants & RLS

- [ ] Every new `public` table has per-role `grant` statements (only the operations
      each role needs, including `service_role`) in the **same migration** that creates
      it. No `grant all … in schema public` and no `alter default privileges … grant all`.
- [ ] Every table reachable through the API has `enable row level security` in the
      **same migration** that creates it.
- [ ] Every policy names its role with `to` (no `to` means it also applies to `anon`).
- [ ] Must-hold conditions such as MFA `aal2` are `as restrictive` policies.
- [ ] No table is left with RLS on and zero policies, and no `for all using (true)`
      blanket policy re-opens a table.
- [ ] Every `UPDATE` / `DELETE` policy has a matching `SELECT` policy.
- [ ] Every `INSERT` / `UPDATE` policy has a `WITH CHECK` clause.
- [ ] Auth calls in policies are wrapped as `(select auth.uid())` / `(select auth.jwt())`.
- [ ] No policy makes an authorization decision from `user_metadata` (use
      `app_metadata` or a roles table).
- [ ] Every column referenced by an RLS predicate is indexed.

## Keys & clients

- [ ] Public clients use `sb_publishable_...` keys and only access tables that have
      grants and RLS in place.
- [ ] No new legacy `anon` / `service_role` key is added (they retire in early 2027).
- [ ] No `sb_secret`, `SUPABASE_SECRET_KEY`, `SUPABASE_SECRET_KEYS`, `service_role`, or
      `SUPABASE_SERVICE_ROLE_KEY` in client-bundled code, a `NEXT_PUBLIC_*` /
      `EXPO_PUBLIC_*` / `VITE_*` env var, a URL/query param, or unsanitized logs.
- [ ] The user-session client and the secret-key / legacy `service_role` admin
      client are separate instances; no user session is attached to the admin client.

## Functions

- [ ] Postgres functions are `SECURITY INVOKER` unless they must be `DEFINER`.
- [ ] Every `SECURITY DEFINER` function sets `search_path = ''`, schema-qualifies its
      relations, and is not in an API-exposed schema.
- [ ] Every Edge Function authenticates with `withSupabase({ auth })`, with
      `verify_jwt = true` for `'user'` and `false` for `'secret'`, `'publishable'` and
      signature-checked `'none'` webhooks; publishable/secret keys are not sent as
      bearer tokens.
- [ ] Every `supabaseAdmin` query on a user path filters by `ctx.userClaims.id`, never
      by an ID from the request.
- [ ] Callers are verified with `getClaims()`; `getUser()` only where a revoked
      session matters. Keys and signatures are compared in constant time, never `===`.
- [ ] No secrets are hardcoded; Postgres is reached through the pooler/client, not a
      fresh per-request connection.

## Workflow

- [ ] All schema, grant and RLS changes are CLI migrations in `supabase/migrations/`,
      not dashboard-only edits.
- [ ] Scripts and CI push to the hosted project with `supabase db push --yes --remote`
      (CLI v3), not a bare `db push` or the deprecated `--linked`.
- [ ] Storage buckets holding private data are `public = false` with storage RLS
      policies.
- [ ] Realtime is enabled per table deliberately, with RLS in mind.
