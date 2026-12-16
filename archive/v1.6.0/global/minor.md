# global: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 43.

## `standards/global/SKILL.md`

- Log structured events with a correlation ID; no PII, tokens, or secrets in log fields.  <!-- L28 -->

## `standards/global/refs/api-design.md`

- Non-CRUD actions as sub-resources: `POST /orders/:id/cancel`, not `POST /cancelOrder`.  <!-- L8 -->
- Lowercase, kebab-case: `/user-profiles`, not `/UserProfiles` or `/user_profiles`.  <!-- L30 -->
- Plural nouns: `/orders`, `/products`. Not `/order`, `/getProducts`.  <!-- L31 -->
- No verbs in base paths. Action sub-resources only: `/orders/:id/cancel`.  <!-- L32 -->
- Nesting max 2 levels: `/users/:id/orders`. Deeper nesting is hard to version, document, and cache.  <!-- L33 -->
- Default: URL path versioning — `/v1/users`, `/v2/users`.  <!-- L37 -->
- Header versioning (`Api-Version: 2`) acceptable for internal APIs.  <!-- L38 -->
- Never mix versions in the same controller module.  <!-- L39 -->
- Support the previous major version for at least 6 months after a new release.  <!-- L40 -->
- Signal retirement with `Deprecation: true` and `Sunset: <date>` headers.  <!-- L41 -->
- Generate from code annotations — not hand-written YAML.  <!-- L69 -->
- Include: request/response schemas, error shapes, auth requirements, worked examples.  <!-- L71 -->
- Review spec in PR. Breaking changes require a version bump.  <!-- L72 -->
- Deeply nested URLs beyond two levels  <!-- L100 -->
- Verb-based URL paths (`/getUser`, `/createOrder`)  <!-- L102 -->

## `standards/global/refs/auth.md`

- **P1 (design):** refresh tokens are one-time-use and rotated, revocable  <!-- L36 -->
- **Session IDs come from a CSPRNG with at least 64 bits of entropy (prefer 128), are  <!-- L61 -->
- **Prefer the `__Host-` cookie prefix (`Secure`, `Path=/`, no `Domain`). Session cookies  <!-- L65 -->
- **Enforce idle and absolute timeouts server-side: idle 2-5 min for high-value flows,  <!-- L68 -->
- **Theft detection fingerprints the session server-side (IP range, `User-Agent`,  <!-- L72 -->
- **Notify the user of a login from a new device; trigger step-up on new device,  <!-- L86 -->
- **P1 (design):** support MFA and require step-up re-authentication for sensitive  <!-- L102 -->
- **Email OTP is not an authenticator (NIST 800-63B-4); SMS/voice is restricted and  <!-- L106 -->
- **P1 (design):** scope service credentials to least privilege, rotate them, and source  <!-- L124 -->
- **Never pre-hash for bcrypt with `bcrypt(sha512(pw))` (password shucking). Accept full  <!-- L138 -->

## `standards/global/refs/cicd.md`

- **Mainline merges are blocked unless required checks pass** — tests, lint, typecheck, plus stack-specific security or migration checks.  <!-- L12 -->
- **Every job sets an explicit timeout, and superseded branch runs are cancelled.**  <!-- L17 -->

## `standards/global/refs/crypto.md`

- **Signatures: Ed25519 or ECDSA P-256. RSA is >=2048 bits (prefer 3072) with OAEP for  <!-- L23 -->
- **P1 (design):** prefer hybrid post-quantum key exchange (`X25519MLKEM768`, RFC 10024) where  <!-- L30 -->
- **One key, one purpose.** Never reuse a key for both encryption and signing, or  <!-- L47 -->
- **TLS 1.3 by default; TLS 1.2 only for legacy clients. Never SSL, TLS 1.0, or 1.1.**  <!-- L62 -->
- **Pinning: SPKI pinning only in clients you control (mobile), always with a backup  <!-- L70 -->

## `standards/global/refs/error-handling.md`

- Replace the original only when it leaks internal details (stack trace, DB schema, internal path).  <!-- L17 -->
- Use `SCREAMING_SNAKE_CASE` error codes tied to domain operations: `ORDER_PAYMENT_FAILED`, `USER_NOT_FOUND`.  <!-- L18 -->
- Emit security events as structured fields (`event`, `level`, `source_ip`, UTC ISO 8601 `datetime`, request ID), not free text. The app identity gets append-only access to log storage, never write or delete.  <!-- L70 -->

## `standards/global/refs/performance.md`

- Virtualize long lists — never render unbounded item counts into the DOM or widget tree.  <!-- L56 -->

## `standards/global/refs/security.md`

- LDAP: escape DN values and filter values separately. Filter escapes: `\ * ( )` and NUL. Use a library encoder. Bind with a least-privilege account, never anonymously.  <!-- L53 -->
- XML: disable DTDs on every parser (Java `disallow-doctype-decl`, .NET `DtdProcessing.Prohibit`, Python `defusedxml`, no `XML_PARSE_NOENT` or `XML_PARSE_DTDLOAD` in libxml2). Never use `java.beans.XMLDecoder` on untrusted input. Cap entity expansion, depth, and payload size.  <!-- L57 -->
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`. Roll out with `max-age=86400` first. Add `includeSubDomains` only when every subdomain serves HTTPS. Add `preload` only after a stable year: removal takes months. Never send HSTS over plain HTTP.  <!-- L64 -->
- Also set `X-Content-Type-Options: nosniff`, `Cross-Origin-Opener-Policy: same-origin`, and `Cross-Origin-Resource-Policy: same-site` (`same-origin` when no sibling subdomain loads the resource). Send `Cache-Control: no-store` on sensitive responses. Strip `X-Powered-By`, versioned `Server`, and `X-AspNet-Version`. Do not rely on `X-XSS-Protection`.  <!-- L65 -->
- Never copy the request `Accept` header into the response `Content-Type`.  <!-- L83 -->
- Keep admin and management endpoints off the public internet. Require MFA if they must be reachable.  <!-- L87 -->
