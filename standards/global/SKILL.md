---
name: global
description: Universal coding standards for any language or stack. It is the one home for cross-language security (untrusted input, injection, output encoding, secrets, logging, access control), error handling and change quality. Use when writing, reviewing, or refactoring code. Concern depth (API design, error handling, security, auth, crypto, CI/CD, AI features) lives in refs/ and is loaded by cook based on the task.
metadata:
  targets: "Language-agnostic · OWASP Top 10 2025 · OWASP API Security Top 10 2023 · NIST SP 800-63B-4"
  last_reviewed: 2026-12-16
---

# Global Standards

These rules apply to every code task in every language; the security rules track the OWASP Top 10 2025.

## Critical — Untrusted input and output

- **Validate all untrusted input on the server, at every boundary, against an allowlist schema.** Treat data from every I/O boundary, including third-party API responses, as untrusted until it is parsed, validated, and narrowed. A matching check in the UI is for user experience only; the server is the source of truth.
- **Never interpolate untrusted input into SQL, shell commands, HTML, file paths or URLs.** Use parameterized queries or an ORM (map table, column and sort names to a server-side allowlist), child-process APIs that take an argv array with no shell, file paths and names the server defines, and origin allowlists for URLs.
- **Encode output for its context at the point of output** (HTML body, attribute, JavaScript, CSS, URL), using the template engine's autoescape. Never build HTML by string concatenation, and never insert unsanitized raw HTML (`innerHTML`, `v-html`, React's escape hatch) without a sanitizer such as DOMPurify. Input filtering does not replace output encoding.
- **Strip CR and LF from untrusted input before it enters a log record**, or log it as a structured field, so a newline cannot forge log lines (log injection).
- **Never fetch a user-supplied URL without an exact-host allowlist (SSRF)**; for hosts customers choose, such as webhooks, follow `refs/security.md`. Allow only `http` and `https`, disable redirects in the outbound client, and block private, loopback and link-local (`169.254.0.0/16`) addresses after resolving the host. Never redirect to a raw `returnUrl` or `url` parameter: allow local paths only (starts with `/`, not `//` or `/\`).
- **Treat LLM output, tool results and retrieved content as untrusted input**, and validate them before use in SQL, shell, HTML or URLs. A destructive or external tool call (delete, pay, send, deploy) needs human confirmation. AI feature rules: `refs/ai.md`.

## Critical — Access control

- **Scope every resource lookup by owner or tenant ID, not by the user-supplied ID alone**, and enforce access control at every endpoint. CORS is not authorization, and authenticated routes never use wildcard CORS: allowlist origins explicitly.
- **Bind requests to an explicit DTO and return a DTO, never a full ORM entity.** Never bind `req.body` to a model that holds `role`, `isAdmin`, `tenantId` or `balance` (mass assignment); use allowlists, not serializer blocklists.
- **Fail closed:** an exception in an auth, permission, or payment path denies the action (OWASP A10:2025). Roll back partial state on failure with a transaction or compensating action; never leave half-applied writes.

## Critical — Secrets and sensitive data

- **Never hardcode secrets, tokens, or credentials, and never ship default credentials or debug mode to production.** Load secrets from the environment or a secret manager, keep `.env*` files out of git and commit an `.env.example` with placeholders, and rotate a leaked secret, because deleting it from the repo or history does not revoke it.
- **Never leak sensitive data, PII, or internal stack details to users, clients, or logs**, such as stack traces or raw database errors in API responses. Return a generic error to the client and log the detail server-side with a correlation ID. Never log secrets, tokens, passwords, session IDs or PII.
- **Store auth tokens in platform secure storage.** Web: `httpOnly` + `Secure` cookies with `SameSite=Lax` (`Strict` for admin or step-up sessions), never `localStorage`/`sessionStorage`. Native: Keychain / Android Keystore.
- **Generate keys, nonces, salts, tokens, and reset codes from a CSPRNG** (`crypto.randomBytes`, `crypto.getRandomValues`, Python `secrets`), never `Math.random()`.
- **Never disable certificate verification outside local tests** (`rejectUnauthorized: false`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `verify=False`, `InsecureSkipVerify`). Fix the trust store instead.

## Major — Errors and resources

- **Handle errors explicitly: every caught error must be handled, logged, or re-thrown with context. Never swallow exceptions or return failures that hide the cause**, and fix the root cause: never silence an error, weaken a test or widen a `catch` to make it pass.
- **Add context when propagating errors** (`new Error('process payment', { cause })`, `fmt.Errorf("process payment: %w", err)`) so failures are diagnosable.
- **Clean up owned resources:** subscriptions, listeners, timers, streams, and connections.

## Major — Design and change quality

- **Add no abstraction, config flag, or extension point without a present caller.** Extract shared logic only when two copies must change together; similar-looking code is not duplication.
- **Keep business decisions in services or domain code**, not in UI components or controllers, which only parse input and render results.
- **Avoid N+1 queries and data waterfalls:** batch or join data access, and run independent calls in parallel at the highest appropriate boundary.
- **Optimize only after measurement.**
- **Keep behavior, naming, and structure consistent with the existing project** unless there is a clear reason to improve it.
- **Before finishing, remove dead code, debug code, and stale fallbacks, and cover changed logic and important edge cases with appropriate verification** (the repo's type checker, linter and tests).
- **In UI code, every control has an accessible label, is reachable and operable by keyboard, and meets WCAG AA contrast (4.5:1 text).**
