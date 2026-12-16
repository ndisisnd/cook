---
last_reviewed: 2026-12-16
---

# Supabase Grants and Row-Level Security

Grants decide whether a role can reach a table at all, and RLS decides which rows it sees. This ref holds the full migration pattern and the cases the main rules only name.

## Critical — The table migration pattern

One migration creates the table, grants each role only what it needs, enables RLS, and writes one policy per operation. Every policy names its role, wraps auth calls, and the filtered column is indexed:

```sql
create table public.posts (
  id bigint generated always as identity primary key,
  author_id uuid not null references auth.users (id),
  body text not null
);

grant select on public.posts to anon;                                -- only if signed-out users must read
grant select, insert, update, delete on public.posts to authenticated;
grant select, insert, update, delete on public.posts to service_role; -- bypasses RLS, not grants

alter table public.posts enable row level security;

create policy "read all" on public.posts for select to anon, authenticated using (true);
create policy "insert own" on public.posts for insert to authenticated
  with check ((select auth.uid()) = author_id);
create policy "update own" on public.posts for update to authenticated
  using ((select auth.uid()) = author_id) with check ((select auth.uid()) = author_id);
create policy "delete own" on public.posts for delete to authenticated
  using ((select auth.uid()) = author_id);

create index on public.posts (author_id);
```

- A `using (true)` `SELECT` policy is fine for data meant to be public. `with check (true)` on a write policy never is: it lets any caller write rows for anyone.
- Naming the role does not make an unsafe predicate safe. A branch such as `auth.uid() is null` is still open to signed-out callers.
- Postgres needs to read a row before it can update or delete it, so the `"update own"` and `"delete own"` policies above only work because the `"read all"` policy lets the caller see the row.

## Critical — Views

A view runs with its owner's rights unless it is created as an invoker view. Since Postgres 15:

```sql
create view public.post_counts with (security_invoker = true) as
  select author_id, count(*) from public.posts group by author_id;
```

## Critical — Role checks without recursion

A policy on a roles table that queries the same roles table fails with "infinite recursion detected in policy". Only then read roles through a `security definer` helper in a private schema, and close its default `EXECUTE` grant. If no policy on that table calls the helper, or the caller can already read the rows it checks, write a plain (invoker) helper or an inline `exists` instead:

```sql
create function private.current_role() returns text
  language sql stable security definer set search_path = ''
as $$ select r.role from public.user_roles r where r.user_id = (select auth.uid()) $$;

revoke execute on function private.current_role() from public, anon;
grant execute on function private.current_role() to authenticated;

create policy "admins manage" on public.audit_log for all to authenticated
  using ((select private.current_role()) = 'admin');
```

A server-controlled claim works too: `(select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin'`.

## Major — Grant details

- A table that the API writes to and that uses an identity or serial column also needs `grant usage, select on sequence … to authenticated`.
- Old `db pull` baselines may still contain `alter default privileges … grant all on tables to anon, authenticated, service_role`. It makes a local `db reset` behave the old way while production does not, so remove it.
- The automatic-grant change affects only `public`. The `auth`, `storage` and `realtime` schemas and custom schemas keep their existing behaviour.

## Major — Restrictive policies

Permissive policies (the default) are combined with OR, so any one that passes lets the row through. A restrictive policy is combined with AND, so it must pass as well:

```sql
create policy "require mfa for updates" on public.profiles as restrictive
  for update to authenticated using ((select auth.jwt() ->> 'aal') = 'aal2');
```
