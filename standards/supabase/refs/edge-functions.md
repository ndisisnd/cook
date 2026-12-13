---
last_reviewed: 2026-12-14
---

# Edge Functions (Deno)

Supabase Edge Functions are Deno TypeScript, deployed to a global runtime, and
**publicly invokable by default**. Treat every function as an internet-facing
endpoint.

## Authenticate every request with withSupabase

The documented pattern is `withSupabase` from `npm:@supabase/server@1`. It checks the
caller before your handler runs and hands you clients already scoped to that caller.

```ts
// Good: user-facing function
import { withSupabase } from "npm:@supabase/server@1";

export default {
  fetch: withSupabase({ auth: "user" }, async (_req, ctx) => {
    // ctx.supabase       — RLS-scoped to the caller
    // ctx.supabaseAdmin  — bypasses RLS
    // ctx.userClaims     — verified identity (id, email, role)
    const { data } = await ctx.supabase.from("profiles").select("*");
    return Response.json(data);
  }),
};
```

Pick the auth mode for the credential the caller sends:

| Mode | Caller sends | `verify_jwt` |
| --- | --- | --- |
| `'user'` | a user JWT in `Authorization` | `true` (the default) |
| `'secret'` / `'secret:<name>'` | a secret key in `apikey` | `false` |
| `'publishable'` | a publishable key in `apikey` | `false` |
| `'none'` | nothing — signed webhooks only, which must verify the signature in code | `false` |

- An array such as `['user', 'secret']` tries each mode in order; the first match wins.
- `verify_jwt` must be `false` for the key and `'none'` modes, because the platform's
  own check only understands legacy JWT keys.
- Use `createSupabaseContext(req, { auth: "user" })` when you need to write your own
  401 response.
- Never send `sb_publishable_...` or `sb_secret_...` as `Authorization: Bearer ...`;
  they are API keys, not JWTs, and go in the `apikey` header.

```toml
# supabase/config.toml (or config.jsonc)
[functions.notify]          # auth: 'user'
verify_jwt = true

[functions.run-automations] # auth: 'secret:automations'
verify_jwt = false
```

## Scope the admin client to the verified caller

`ctx.supabaseAdmin` bypasses RLS, so every query it runs for a user must filter by
that user's verified ID. Never take the ID from the request body or query string on a
user-facing path — the caller controls those.

```ts
// Good: the ID comes from the verified token
fetch: withSupabase({ auth: "user" }, async (_req, ctx) => {
  const { data } = await ctx.supabaseAdmin
    .from("usage")
    .select("*")
    .eq("user_id", ctx.userClaims!.id);
  return Response.json(data);
}),

// Never: the caller picks whose data the admin client reads
const { user_id } = await req.json();
await ctx.supabaseAdmin.from("usage").select("*").eq("user_id", user_id);
```

A service call authenticated with `auth: 'secret'` may take an ID from the body,
because the caller is a trusted backend, not a user.

## getClaims() to verify; getUser() when revocation matters

`supabase.auth.getClaims()` checks the JWT's signature and expiry. With asymmetric
signing keys (ECC or RSA) it verifies locally against cached public keys; with the
legacy shared secret it calls the Auth server. Prefer it over `getUser()`.

An unexpired token stays valid even after its session is revoked (for example, the
user signed out on another device). Call `getUser()`, which always asks the Auth
server, only where that gap matters. Never authorize from `getSession()` on the
server.

## Compare keys and signatures in constant time

Prefer `withSupabase({ auth: "secret" })`, which checks the key for you. When you must
compare a key, token or signature yourself, `===` leaks how many leading characters
matched. Hash both values to the same length, then compare in constant time:

```ts
import { timingSafeEqual } from "jsr:@std/crypto/timing-safe-equal";

const encoder = new TextEncoder();
async function safeEqual(actual: string, expected: string): Promise<boolean> {
  const [a, b] = await Promise.all([
    crypto.subtle.digest("SHA-256", encoder.encode(actual)),
    crypto.subtle.digest("SHA-256", encoder.encode(expected)),
  ]);
  return timingSafeEqual(a, b);
}

// Never: apikey !== expectedKey
```

There is no `crypto.subtle.timingSafeEqual`. `timingSafeEqual` from `node:crypto`
also works, but it throws on unequal lengths, so hash first there too.

## Read secrets from the environment, never hardcode

Secrets come from Supabase project secrets / `Deno.env`. A literal key in function
source is committed to git and shipped on deploy.

```ts
// Good
const key = Deno.env.get("STRIPE_SECRET_KEY")!;
// Never: literal secret in source
const key = "sk_live_51H...";
```

If a function must bypass RLS without `withSupabase`, read an `sb_secret_...` key
from `SUPABASE_SECRET_KEYS`, a JSON object keyed by name:

```ts
const secretKeys = JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS")!);
const admin = createClient(Deno.env.get("SUPABASE_URL")!, secretKeys["default"]);
```

The legacy `SUPABASE_SERVICE_ROLE_KEY` still works until the legacy keys retire in
early 2027; new code must not use it (see [`keys-and-clients.md`](keys-and-clients.md)).

## Treat Postgres as a pooled remote

Edge Functions are serverless and may run many concurrent invocations. Opening a
fresh direct connection per request exhausts Postgres connection slots. Use the
Supabase client (which goes through PostgREST) or the connection pooler / a
serverless-friendly driver — never a new direct `Pool` per invocation.

```ts
// Never: a fresh direct connection on every request
Deno.serve(async () => {
  const pool = new Pool({ connectionString: DIRECT_DB_URL }, 1);  // leaks slots
  // ...
});
```
