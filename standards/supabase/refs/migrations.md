---
last_reviewed: 2026-12-14
---

# Migrations & Workflow

Supabase schema lives in version-controlled SQL, applied through the Supabase CLI.
Generic Postgres migration discipline — expand-contract, concurrent index builds,
non-blocking changes on hot tables — is owned by
[`database/refs/postgresql-best-practices.md`](../../database/refs/postgresql-best-practices.md);
this ref covers the Supabase-specific workflow. Targets Supabase CLI v3 (v3.0.0,
2026-11-02).

## All schema, grant and RLS changes go through CLI migrations

Edits made only in the Studio dashboard create silent drift: the live schema diverges
from the repo and the next push / deploy can clobber or resurrect objects. Every
change lands as a file in `supabase/migrations/`.

```bash
supabase migration new add_profiles      # creates a timestamped .sql file
# edit the generated SQL, commit it
supabase db push                          # CLI v3: applies to the LOCAL database
supabase db push --remote                 # applies to the linked hosted project
```

## CLI v3 pushes to the local database by default

In CLI v3 a bare `supabase db push` targets the local stack. To change the hosted
project, pass `--remote`. A hosted change also asks for consent; the default answer is
No, so an unattended run fails with `HostedMutationConsentRequiredError` unless it
passes `--yes` (or sets `SUPABASE_YES=1`).

```bash
# CI: push to the linked project
supabase db push --yes --remote

# Another project or a branch: write the value with "=", and put --remote last
supabase db push --yes --remote=<project-ref>
```

- `--linked`, `--project-ref` and `--db-url` still work in v3 but print a warning and
  are **removed in v4**. Do not use them in new scripts.
- `supabase db push --linked --yes` is the only form that works on both v2 and v3.
  Use it only while a pipeline still runs v2.
- `supabase link --project-ref <ref>` is unchanged.
- The CLI also reads `supabase/config.jsonc` (from 3.1.0) as an alternative to
  `config.toml`. Keep one config file per project.

## Declarative schemas

With declarative schemas, the desired schema lives in `supabase/schemas/`. Generate
the migration from it with `supabase db schema declarative sync`, review the SQL, and
commit both. Bootstrap from an existing hosted project with
`supabase db schema declarative generate --remote`.

## Write grants and RLS policies as explicit SQL

ORM-generated migrations do not capture grants or RLS policies (the generic
`database` rule "generated ORM migrations don't reliably capture Row-Level Security"
points here). The per-role `grant` statements, the `enable row level security`
statement and every `create policy` belong in the same migration that creates the
table — see [`rls.md`](rls.md).

## Storage buckets are private by default — gate with storage RLS

Create buckets private and add policies on `storage.objects`. A `public = true`
bucket serves its objects to anyone with the URL — only correct for genuinely public
assets, never for user or private data.

```sql
-- Good: private bucket + an RLS policy scoping objects to their owner's folder
insert into storage.buckets (id, name, public) values ('avatars', 'avatars', false);

create policy "own folder read" on storage.objects
  for select to authenticated using (
    bucket_id = 'avatars'
    and (select auth.uid())::text = (storage.foldername(name))[1]
  );

-- Never: a public bucket holding private user data
insert into storage.buckets (id, name, public) values ('docs', 'docs', true);
```

## Realtime is opt-in per table

Add a table to the `supabase_realtime` publication deliberately, not wholesale. RLS
applies to Realtime: a `postgres_changes` subscription only emits rows the subscriber
can `SELECT`, so the table's policies are also its broadcast filter.
