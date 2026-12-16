---
last_reviewed: 2026-12-16
---

# Security And Authentication

Next.js deployment and header security. Server Action, Route Handler, proxy and data-boundary rules live in `SKILL.md`. Generic rules: `global/refs/security.md`, `global/refs/auth.md`; client rules: `react/SKILL.md`.

## Major — Server Action origins and keys

- **When a reverse proxy forwards its own host instead of the public one, list the public hosts in `experimental.serverActions.allowedOrigins`.** Next.js aborts a Server Action whose `Origin` does not match `Host` or `X-Forwarded-Host`. Entries are `host[:port]` and `*.` wildcards; a bare `example.com` does not match its subdomains.
- **Multi-instance self-hosting: set `NEXT_SERVER_ACTIONS_ENCRYPTION_KEY`** (a base64 AES key of 16, 24, or 32 bytes) so all instances share one key.
- **Read sessions in a `server-only` helper (`lib/auth.ts`) that DAL functions call.** Set session cookies only on the server, from a Server Action or Route Handler.

## Major — headers and CSP

- **Set security headers in `proxy.ts` or through `headers()` in `next.config.ts`.** Header values and CSP policy: `global/refs/security.md`.
- **Nonce-based CSP requires dynamic rendering and is incompatible with Partial Prerendering.** Generate the nonce in `proxy.ts`, pass it in a request header (`x-nonce`) and the CSP header, and read it with `headers()` in a Server Component. Without nonces, set the CSP in `next.config.ts` `headers()`.
