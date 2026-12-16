---
last_reviewed: 2026-12-16
---

# Error Handling

Where errors are mapped, what the error body looks like, and which failures are logged as security events. Swallowing, context and leak rules are in `SKILL.md`; status codes are in [api-design.md](api-design.md).

## Major — Layers and error bodies

- **Map domain errors to HTTP responses globally at the API layer, not per handler.** The domain layer throws pure business errors with no HTTP status codes, and the infrastructure layer wraps third-party exceptions so raw DB or driver errors never leak upward.
- **Send errors as `{ "error": { "code", "message", "traceId", "details" } }`** with a stable `SCREAMING_SNAKE_CASE` code tied to the domain operation (`ORDER_PAYMENT_FAILED`). A `404` for a missing resource and for one the caller may not see is identical, never distinguished from a `403`.

## Major — Security logging

- **Write an audit log entry for deletions, password changes and privilege escalation, and alert on repeated auth failures.** Emit security events as structured fields (event, user, source IP, UTC time, request ID), and give the app append-only access to log storage.
