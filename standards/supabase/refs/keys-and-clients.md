---
last_reviewed: 2026-12-16
---

# Keys and Client Boundary

Supabase ships public and elevated API keys with opposite trust levels. Mixing them up is the most common cause of a Supabase data breach. Auth flows (JWT verification, OAuth, sessions) live in `global/refs/auth.md`.

## Critical — Which key goes where

| Key | Respects RLS? | Where it may live |
| --- | --- | --- |
| `sb_publishable_...` | Yes, as the `anon` / `authenticated` roles | Browsers, mobile apps, public clients, but only when grants and RLS protect every table it can reach |
| `anon` (legacy JWT) | Yes | Existing code only; retiring early 2027 |
| `sb_secret_...` | No, it acts as `service_role` | Backend and Edge Functions only |
| `service_role` (legacy JWT) | No | Existing code only; retiring early 2027 |

- Neither new key is a JWT. A key string that starts with `eyJ` is a legacy key.
- Until retirement, legacy keys keep working until they are disabled under Settings > API Keys. The date has moved once already, so do not plan around it.
- `createClient` itself is unchanged: only the key passed to it changes.
- Moving to the new API keys is separate from moving to JWT signing keys. User access tokens stay signed by the legacy shared secret until the signing keys are migrated too.

## Major — Two clients in server-side rendering

Build the user client and the admin client as separate instances with separate keys:

```ts
const userClient = createServerClient(url, publishableKey, { cookies }); // RLS applies
const adminClient = createClient(url, process.env.SUPABASE_SECRET_KEY!, { // RLS bypassed
  auth: { autoRefreshToken: false, persistSession: false },
});
```

Use the admin client only for trusted server tasks such as webhooks, backfills and cross-user reads, and use the user client everywhere RLS should apply.
