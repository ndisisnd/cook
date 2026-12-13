---
last_reviewed: 2026-12-14
---

# Supabase Grants and Row-Level Security

Grants decide whether a role can reach a table at all; RLS decides which rows it sees.
Both are the security model when a client holds a publishable key. Get either wrong
and the data is either unreachable or world-readable. This ref is the detailed home for
the SKILL's P0 grant and RLS rules. Generic Postgres concerns (indexing in general,
constraints, expand-contract) stay in
[`database/refs/postgresql-best-practices.md`](../../database/refs/postgresql-best-practices.md);
here we cover only the Supabase platform contract.

## Grant, enable RLS and write policies in one migration

Since 2026-10-30 a new table in `public` gets **no automatic privileges** for `anon`,
`authenticated` or `service_role` on every Supabase project (new projects since
2026-05-30). Until it is granted, the API returns `42501`. Tables created before a
project's cut-over keep their old grants. RLS is still **off by default**, so a table
that is granted but not RLS-protected is a full data leak.

Put all three in the migration that creates the table, so there is no window where the
table is open or broken:

```sql
-- Good: grant only what each role needs, enable RLS, then policies
create table public.profiles (
  id uuid primary key references auth.users (id),
  user_id uuid not null,
  display_name text
);

grant select on public.profiles to anon;                                   -- only if signed-out users must read
grant select, insert, update, delete on public.profiles to authenticated;  -- only the operations the app uses
grant select, insert, update, delete on public.profiles to service_role;   -- service_role bypasses RLS, not grants

alter table public.profiles enable row level security;

create policy "select own" on public.profiles
  for select to authenticated using ((select auth.uid()) = user_id);

-- Never: create table with no grant and no enable — broken for the API, then
-- "fixed" by a blanket grant that leaves it unprotected
create table public.profiles (...);
```

- A table written through the API that uses an identity or serial column also needs
  `grant usage, select on sequence … to authenticated`.
- **Never** fix a `42501` with `grant all on all tables in schema public`, or by
  restoring `alter default privileges … grant all on tables to anon, authenticated,
  service_role`. That re-opens every future table.
- Old `db pull` baselines may still contain that `alter default privileges` line. It
  makes local `db reset` behave the old way while production does not. Remove it.
- The `auth`, `storage` and `realtime` schemas and custom schemas are not affected.

## Every policy names its role

A policy with no `to` clause applies to `public`, a role every role belongs to —
including `anon`, the signed-out caller. Always name the role.

```sql
-- Good: only signed-in users
create policy "select own" on public.profiles
  for select to authenticated using ((select auth.uid()) = user_id);

-- Never: no `to` — also evaluated for anon
create policy "select own" on public.profiles
  for select using ((select auth.uid()) = user_id);
```

Naming the role does not make an unsafe predicate safe: an `auth.uid() is null`
branch is still open.

## RLS-on means deny-by-default — write a policy per operation

Once enabled, every row is denied until a policy grants it. Write a separate policy
per operation when the predicates differ; do not paper over it with `for all using
(true)`, which re-opens the table.

```sql
-- Good: explicit per-operation policies
create policy "select own" on public.profiles
  for select to authenticated using ((select auth.uid()) = user_id);
create policy "insert own" on public.profiles
  for insert to authenticated with check ((select auth.uid()) = user_id);

-- Never: blanket allow re-exposes everything
create policy "open" on public.profiles for all using (true);
```

## Restrictive policies for conditions that must always hold

Permissive policies (the default) are ORed: any one that passes lets the row through.
A restrictive policy is ANDed with them, so it must pass too. Use it for a condition no
other policy may bypass, such as MFA.

```sql
-- Good: updates require an MFA session, whatever the permissive policies say
create policy "require mfa for updates" on public.profiles
  as restrictive
  for update
  to authenticated
  using ((select auth.jwt() ->> 'aal') = 'aal2');
```

## Pair every UPDATE / DELETE with a SELECT policy

Postgres must read the existing row to evaluate an `UPDATE`/`DELETE` `USING` clause.
With no `SELECT` policy the row is invisible, so the write silently matches nothing.

```sql
-- Good
create policy "select own" on public.posts
  for select to authenticated using ((select auth.uid()) = author_id);
create policy "delete own" on public.posts
  for delete to authenticated using ((select auth.uid()) = author_id);

-- Never: delete policy with no select policy — deletes affect 0 rows, silently
create policy "delete own" on public.posts
  for delete to authenticated using ((select auth.uid()) = author_id);
```

## Use WITH CHECK on INSERT / UPDATE

`USING` filters which rows are visible to the operation; `WITH CHECK` validates the
*new* row's contents. Without it a user can insert or rewrite a row they could never
own — e.g. setting someone else's `user_id`.

```sql
-- Good: the row being written must belong to the caller
create policy "insert own" on public.profiles
  for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "update own" on public.profiles
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- Never: using but no with check — caller can write a row owned by someone else
create policy "update own" on public.profiles
  for update to authenticated using ((select auth.uid()) = user_id);
```

## Wrap auth calls as (select auth.uid()) / (select auth.jwt())

A bare `auth.uid()` in a predicate is re-evaluated **per row**. Wrapping it in a
scalar subquery lets the planner evaluate it once per statement (an initplan) and
cache the result — a large win on any scanned table. The wrapper only works when the
result does not depend on row data.

```sql
-- Good: evaluated once per statement
using ((select auth.uid()) = user_id)

-- Slow: re-evaluated for every row scanned
using (auth.uid() = user_id)
```

## Authorize on app_metadata, never user_metadata

`user_metadata` is editable by the authenticated user via the client SDK — basing a
policy on it lets a user grant themselves access. `app_metadata` is server-controlled
(set with the admin API), or join a roles table through a `security definer` helper.

```sql
-- Good: server-controlled claim
create policy "admins read all" on public.audit_log
  for select to authenticated using (
    (select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'
  );

-- Never: user_metadata is attacker-controlled
create policy "admins read all" on public.audit_log
  for select to authenticated using (
    (select auth.jwt() -> 'user_metadata' ->> 'role') = 'admin'
  );
```

## Index every column referenced in an RLS predicate

RLS predicates become a per-query filter on every request. An unindexed `user_id` /
`tenant_id` referenced in a policy is a sequential scan on each call. This sharpens
the generic indexing rule in `database` — the difference is that here the predicate
column is *implicit*, added by the policy, so it is easy to miss.

```sql
create index on public.profiles (user_id);   -- referenced by every policy above
```

## Storage and Realtime inherit RLS

`storage.objects` is a normal table — gate bucket access with RLS policies on it, and
keep buckets private by default. Realtime `postgres_changes` only emits rows the
subscriber's RLS lets them `SELECT`, so the same policies protect the live stream;
enable Realtime per-table deliberately rather than globally.
