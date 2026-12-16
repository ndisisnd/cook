<!-- AUTO-GENERATED from SKILL.md frontmatters — do not edit manually -->
# supabase Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **supabase** | `supabase/config.toml`, `supabase/config.jsonc`, `supabase/migrations/*.sql`, `supabase/schemas/**`, `supabase/functions/**`, `**/supabase/**` | supabase, row level security, rls policy, policy, auth.uid, publishable key, secret key, sb_publishable, sb_secret, service_role, anon key, apikey, edge function, withSupabase, getClaims, security definer, security_invoker, search_path, app_metadata, verify_jwt, realtime, storage bucket |
| supabase → rls | `supabase/migrations/*.sql`, `supabase/schemas/**` | row level security, rls policy, policy, auth.uid, auth.jwt, with check, app_metadata, user_metadata, security definer, security_invoker |
| supabase → keys-and-clients | `**/supabase/**` | publishable key, secret key, sb_publishable, sb_secret, service_role, service role key, anon key, supabase-js |
| supabase → edge-functions | `supabase/functions/**` | edge function, deno, verify_jwt, apikey, withSupabase, @supabase/server, getClaims, SUPABASE_SECRET_KEYS, SUPABASE_PUBLISHABLE_KEYS |
| supabase → tooling | `supabase/config.toml`, `supabase/config.jsonc`, `supabase/tests/**` | supabase db advisors, supabase db lint, supabase test db, pgtap |
| supabase → migrations | `supabase/migrations/*.sql`, `supabase/schemas/**`, `supabase/config.toml`, `supabase/config.jsonc` | supabase cli, supabase db push, declarative schema, postgrest, storage bucket, realtime |

> Load `<SKILLS>/supabase/SKILL.md` for any Supabase platform work — table grants, RLS policies, the publishable/secret key boundary, Postgres/Edge functions, and the CLI migration workflow. It co-loads with `<SKILLS>/database/SKILL.md` (generic Postgres) on a `supabase/migrations/*.sql` change — domains stack.
> Load `<SKILLS>/supabase/refs/rls.md` when creating a table, writing per-role grants, views, `SECURITY DEFINER` role helpers, or writing or reviewing Row-Level Security policies, `auth.uid()`/`auth.jwt()` predicates, `WITH CHECK`, or `app_metadata` vs `user_metadata` authorization.
> Load `<SKILLS>/supabase/refs/keys-and-clients.md` when touching publishable/secret keys, legacy `anon`/`service_role` keys, browser/mobile client setup, or SSR admin-client separation.
> Load `<SKILLS>/supabase/refs/edge-functions.md` when writing Deno Edge Functions — `withSupabase`, `verify_jwt`, `getClaims`, user JWTs, `apikey` header auth, project secrets, or Postgres connection handling.
> Load `<SKILLS>/supabase/refs/migrations.md` when touching `supabase/migrations`, `supabase/schemas`, the Supabase CLI workflow (`db push --remote`), storage buckets, or Realtime publications.
> Load `<SKILLS>/supabase/refs/tooling.md` when setting up or running `supabase db advisors`, `db lint` or `test db`, or writing pgTAP RLS tests.

> **Co-load:** Supabase is Postgres, so a `supabase/migrations/*.sql` change resolves **both** `domain:database` and `domain:supabase`; an Edge Function under `supabase/functions/**` resolves `domain:supabase` (and `domain:typescript`, being Deno TS). Supabase-specific intent (`row level security`, `sb_secret`, `service_role`, `auth.uid`) routes to `supabase`; generic Postgres terms (`migration`, `postgres`, `index`, `transaction`, `rls`) stay on `database`.
