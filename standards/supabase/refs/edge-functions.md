---
last_reviewed: 2026-12-16
---

# Edge Functions (Deno)

Supabase Edge Functions are Deno TypeScript and publicly invokable by default, so every function is an internet-facing endpoint.

## Critical — Authenticate with withSupabase

`withSupabase` from `npm:@supabase/server@1` checks the caller before your handler runs and hands you clients already scoped to that caller:

```ts
import { withSupabase } from "npm:@supabase/server@1";

export default {
  fetch: withSupabase({ auth: "user" }, async (_req, ctx) => {
    // ctx.supabase is RLS-scoped to the caller; ctx.supabaseAdmin bypasses RLS.
    const { data } = await ctx.supabaseAdmin
      .from("usage").select("*").eq("user_id", ctx.userClaims!.id); // never an ID from the body
    return Response.json(data);
  }),
};
```

Pick the auth mode for the credential the caller sends, and set `verify_jwt` in `supabase/config.toml` to match:

| Mode | Caller sends | `verify_jwt` |
| --- | --- | --- |
| `'user'` | a user JWT in `Authorization` | `true` (the default) |
| `'secret'` / `'secret:<name>'` | a secret key in the `apikey` header | `false` |
| `'publishable'` | a publishable key in the `apikey` header | `false` |
| `'none'` | nothing; signed webhooks only, which verify the signature in code | `false` |

- `verify_jwt` must be `false` for the key modes and `'none'`, because the platform's own check only understands legacy JWT keys.
- Publishable and secret keys are API keys, not JWTs. Send them in the `apikey` header, never as `Authorization: Bearer …`.
- An array such as `['user', 'secret']` tries each mode in order, and the first match wins. Use `createSupabaseContext(req, { auth: "user" })` when you need to write your own 401 response.
- A service call authenticated with `auth: 'secret'` may take a user ID from the body, because the caller is a trusted backend.

## Major — Secrets and clients without withSupabase

- `SUPABASE_SECRET_KEYS` is a JSON object keyed by name, not a single key string: `JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS")!)["default"]`.
- The legacy `SUPABASE_SERVICE_ROLE_KEY` still works until the legacy keys retire, but new code must not use it.
- There is no `crypto.subtle.timingSafeEqual`. Use `timingSafeEqual` from `jsr:@std/crypto/timing-safe-equal` on SHA-256 digests of both values. `node:crypto`'s version also works but throws on unequal lengths, so hash first there too.
- `getClaims()` verifies the JWT locally when the project uses asymmetric signing keys, and calls the Auth server when it still uses the legacy shared secret.
