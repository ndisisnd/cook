---
last_reviewed: 2026-12-16
---

# Security

Depth for web and API security beyond the injection, encoding, SSRF and secrets rules in `SKILL.md`. Authentication and sessions live in [auth.md](auth.md), cryptography in [crypto.md](crypto.md), and rules for apps that call AI models in [ai.md](ai.md).

## Tools first

Run secret scanning (gitleaks or trufflehog) and a dependency audit (`npm audit --audit-level=high` or `osv-scanner`) in CI, and fix what they report. They find known key formats and known CVEs, not the design flaws below.

## Critical — Input and injection

- Never use `dangerouslySetInnerHTML` or equivalent without explicit sanitization.
- **Never construct URLs from unsanitized user input.**
- **Allowlist, never denylist, and canonicalize before validating** (Unicode normalize, URL-decode), not after. Anchor regexes on structured fields (`^...$`), because an unanchored match passes `evil<valid>`. Bound length and avoid nested quantifiers (ReDoS).
- **Never interpolate untrusted input into a shell command; shell out last and use a library call first.** Otherwise use safe child-process APIs that pass argv as an array with no shell (Node `execFile`, Python `subprocess.run([...])` without `shell=True`). Put `--` before user-supplied args (`curl -- "$url"`) so a value like `-o` is not read as an option, and allowlist the command and each argument. Escaping alone is not a defense.
- **When encoding output, always quote attribute values, percent-encode URL parameter values only (never a whole URL), and never put user data in `on*` handler attributes**, because HTML encoding does not protect the JavaScript inside.
- **Block prototype pollution:** no unsafe deep-merge of user objects. Block the keys `__proto__`, `constructor` and `prototype`, and use `Map`, `Set`, or `Object.create(null)` for dictionaries keyed by user input.
- **Never deserialize untrusted input with a native object format** (`pickle.loads`, `yaml.load`, PHP `unserialize`, .NET `BinaryFormatter`, Java `ObjectInputStream`). Prefer plain JSON plus schema validation, and verify the signature before deserializing signed data, updates or artifacts; never trust an unverified JWT or cookie.
- **Check external redirect and fetch targets (webhooks, URL previews, imports of a user-supplied URL) with a URL parser against exact origin allowlists where the sink requires them, plus a private-IP block.** No wildcard domains and no substring or `startsWith` checks. For arbitrary targets, connect to the IP you verified as public, add an egress firewall, and on AWS require IMDSv2.

## Major — Request surface

- **Cap body size at the edge and reject unknown fields against the schema** (OpenAPI, JSON Schema).
- **Validate an email address by a single-use, time-limited token, not by regex.** Limits: local part 64 characters, total 254.
- **Never put tokens, keys, or passwords in URL query strings.**
- **Treat uploads as hostile.** Allowlist extensions after decoding the filename, check magic bytes and MIME, never trust the client `Content-Type`, and reject double extensions (`.jpg.php`) and null bytes. Store files under a server-generated UUID name outside the webroot, serve them through a handler that maps an ID to the file, re-encode images, and cap size, including after decompression for archives.
- **Never ship security misconfiguration: send CSP and HSTS headers, and no debug mode, default credentials or wildcard CORS.** Send CSP as an HTTP header, not `<meta>`, starting in `Content-Security-Policy-Report-Only`. Prefer a per-request nonce with `'strict-dynamic'` over domain allowlists, always set `object-src 'none'`, `base-uri 'none'` and `frame-ancestors`, and never allow `'unsafe-inline'` or `'unsafe-eval'` in `script-src`.
