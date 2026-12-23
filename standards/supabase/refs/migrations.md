---
last_reviewed: 2026-12-16
---

# Migrations and Workflow

Supabase schema lives in version-controlled SQL applied by the Supabase CLI (v3). Generic Postgres migration safety (locks, `CONCURRENTLY`, `NOT VALID`) lives in `database/refs/postgresql.md`, and the expand-contract recipe in `database/refs/migrations.md`.

## Major — CLI v3 commands

```bash
supabase migration new add_profiles     # creates a timestamped .sql file to edit and commit
supabase db push                        # CLI v3: applies to the LOCAL database
supabase db push --yes --remote         # CI: applies to the linked hosted project
supabase db push --yes --remote=<ref>   # another project or branch: use "=", and put it last
```

- A hosted push asks for consent and defaults to No, so an unattended run without `--yes` (or `SUPABASE_YES=1`) fails with `HostedMutationConsentRequiredError`.
- Upgrade CI pipelines to CLI v3. `--linked`, `--project-ref` and `--db-url` print a warning in v3 and are removed in v4.
- The CLI reads `supabase/config.jsonc` (from 3.1.0) as an alternative to `config.toml`. Keep exactly one config file per project.

## Major — Declarative schemas

With declarative schemas, the desired schema lives in `supabase/schemas/`. Generate the migration with `supabase db schema declarative sync`, review the SQL, and commit both. Bootstrap from an existing hosted project with `supabase db schema declarative generate --remote`.

## Major — Storage buckets

Create buckets private and scope objects with policies on `storage.objects`:

```sql
insert into storage.buckets (id, name, public) values ('avatars', 'avatars', false);

create policy "own folder read" on storage.objects for select to authenticated using (
  bucket_id = 'avatars' and (select auth.uid())::text = (storage.foldername(name))[1]
);
```

## Major — Realtime

Add tables to the `supabase_realtime` publication one by one, not wholesale. RLS filters `INSERT` and `UPDATE` events to rows the subscriber can read. `DELETE` events reach every subscriber, with only the primary key when RLS is on, so keep secrets out of primary keys and re-check access before acting on a delete event.
