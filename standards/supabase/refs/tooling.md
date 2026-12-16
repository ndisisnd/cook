---
last_reviewed: 2026-12-17
---

# Supabase Checks

The commands that enforce the Supabase rules, and what each one covers. They run against a database, so start the local stack and apply every migration first.

## Major — Run the checks

```bash
supabase start
supabase db reset                                         # apply every migration to the local database
supabase db advisors --type security --fail-on error      # add --remote to check the hosted project
supabase db advisors --type performance --fail-on warn
supabase db lint --fail-on error                          # lint takes warning|error, not warn
supabase test db                                          # runs supabase/tests/*.sql (pgTAP)
```

- `db advisors` is marked "planned for deprecation" in favour of `supabase issues`, but its flags remain supported in CLI v3.6. Check the CLI release notes before relying on it in a new pipeline.
- `db lint` runs `plpgsql_check`, which catches broken function bodies such as wrong column names.
- Lint `supabase/migrations/*.sql` with Squawk as well, before the database exists: the kit is in `database/refs/tooling.md`.

## Major — What the advisors catch, and what they do not

| Rule | Advisor lint |
| --- | --- |
| RLS enabled on every public table | 0013 `rls_disabled_in_public` (error) |
| No policy reads `user_metadata` | 0015 `rls_references_user_metadata` (error) |
| Views use `security_invoker` | 0010 `security_definer_view` (error) |
| Definer functions pin `search_path` | 0011 `function_search_path_mutable` |
| Definer functions are not executable by `anon` / `authenticated` | 0028 / 0029 |
| No `using (true)` / `with check (true)` on writes | 0024 `permissive_rls_policy` |
| Auth calls wrapped in `(select …)` | 0003 `auth_rls_initplan` (performance) |
| Foreign-key columns indexed | 0001 `unindexed_foreign_keys` (performance) |

No advisor checks that a policy names its role with `to`, that every `UPDATE` or `DELETE` policy has a matching `SELECT` policy, or that an admin client filters by the verified caller. Cover the first two with a pgTAP test such as `select is((select count(*) from pg_policies where schemaname = 'public' and roles = '{public}'), 0::bigint);`.
