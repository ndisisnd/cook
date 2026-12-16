---
last_reviewed: 2026-12-16
---

# Auth

Authentication, sessions, CSRF, authorization and credential handling. Token storage is in `SKILL.md`; algorithms are in [crypto.md](crypto.md).

## Critical — OAuth and tokens

- **PKCE on every OAuth2 authorization-code flow; never the implicit or password grant.**
- **PKCE uses `S256`, never `plain`. Reject a `code_verifier` when the auth request had
  no `code_challenge` (downgrade).** Redirect URIs are `https` (`http` only for native loopback); send `nonce` for OIDC and check `iss` when several auth servers exist (mix-up).
- **Every authorization-code flow sends a `state` value verified on callback and validates `redirect_uri` against an exact-match allowlist.**
- **Verify the JWT signature with a pinned algorithm and the expected key; never trust `decode` output for authorization, and reject `alg:none`. Validate `aud` and `iss`.** Call `jwt.verify()` with an explicit `algorithms` option, and parse the decoded payload with a schema instead of casting it with `as`.
- **Access tokens are short-lived and carry `exp`; no long-lived JWT without a revocation path.** Refresh tokens are single-use, rotated on every refresh, and revoked server-side on logout. Never put a bearer token in a URL.

## Critical — Sessions and CSRF

- **Cookie-based auth requires CSRF defense on every state-changing request:** a synchronizer token or signed double-submit token, or `SameSite` plus an `Origin` check. `SameSite=Lax` alone does not cover a state-changing `GET`.
- **Regenerate the session on login and privilege change, enforce a server-side expiry, and invalidate the session on logout** (session fixation).

## Critical — Authorization

- **Authorization is deny-by-default and additive: start from zero and grant up**, with a role guard on every route, so no admin route is reachable without one.
- **Return the same `404` for "missing" and "not yours"; a `403` leaks existence.** Look up only the caller's own objects to get there. Never let the client choose a weaker auth method. Random UUIDs are defense in depth, not access control.

## Critical — Credentials

- **Hash passwords with argon2id, scrypt or bcrypt; never MD5, SHA-1 or plaintext.** Minimum parameters: argon2id `m=19456` (19 MiB), `t=2`, `p=1`; scrypt `N=2^17`, `r=8`, `p=1`; bcrypt cost 10 or more (72-byte input limit, legacy only); PBKDF2-HMAC-SHA256 with 600,000 iterations (FIPS only). Store the PHC string so the parameters travel with the hash.
- **Rate-limit and back off repeated auth failures on login, token, OTP, and password-reset endpoints, per IP, per account, and globally;** missing rate limiting on auth is an insecure design. Never lock an account permanently (it becomes a denial-of-service lever) and never lock on reset requests; use expiring throttles and alerts.
- **Password-reset and recovery tokens are single-use, short-expiry, 32+ bytes from a CSPRNG, and stored hashed.** Build the reset URL from a hardcoded or allowlisted domain, never the `Host` header. Never auto-login after a reset, and invalidate active sessions when the reset completes.
- **Auth responses must not reveal whether an account exists:** use a uniform message, status, and timing across login, registration, and reset, and a generic `401` message that never exposes the specific reason.
- **Compare secrets, tokens, signatures and hashes in constant time** (`crypto.timingSafeEqual` on equal-length buffers), never with `==` or `===`.

## Major — Step-up, services and password policy

- **Require re-authentication for a password or email change, a payment, or a privilege grant, and approve a high-risk action against the exact data shown** (amount, payee): single-use, short-lived, verified server-side, and restarted if the data changes.
- **Machine-to-machine auth uses mTLS or short-lived signed tokens (OAuth2 client credentials or workload identity), never a long-lived static API key shared across services.** The receiving service verifies the caller's identity (client certificate, or token `aud` and `iss`), never network reachability alone. Never forward the external user's token to another service; mint a separate internal identity.
- **Password policy per NIST SP 800-63B-4:** minimum 15 characters when the password is the only factor and 8 when it is part of MFA, allow at least 64, no composition rules, no scheduled rotation (force a change only on evidence of compromise), and check new passwords against a breached-password blocklist through a k-anonymity range query.
