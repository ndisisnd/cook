---
last_reviewed: 2026-12-27
---

# API Design

HTTP API contracts: verbs, status codes, pagination, versioning, repeated writes, rate limits and streams. Error layering and the error body live in [error-handling.md](error-handling.md), CSRF in [auth.md](auth.md), and webhooks and calls to other services in [integrations.md](integrations.md).

## Major — Contract

- **`GET` is read-only and idempotent; it never mutates state**, because search engines, CDNs and prefetchers cache and replay `GET` requests.
- **Paginate every list with a server-enforced limit:** default `limit: 20`, max `100`, and reject requests above the max. Prefer cursor-based pagination (`cursor` + `limit`) for large or live datasets.
- **Never ship a breaking change (field removal, rename, status code change) without a version bump**, and retire old versions on a published schedule (`Deprecation` and `Sunset` headers) so deprecated or undocumented endpoints do not stay reachable.
- **Every public API has an OpenAPI 3.1+ description** (3.2.0 is current) covering request and response schemas, error shapes and auth requirements, reviewed in the PR. Generating it from code and writing it first are both fine.

## Major — Repeated writes and lost updates

- **Accept an idempotency key on every create or payment endpoint that a client may retry.** Store it under a unique constraint with the caller's ID, a fingerprint of the request, and the response. Insert the key first and let the constraint decide; never check and then insert. The same key and request returns the stored response, a different request with that key gets 422, and a repeat while the first still runs gets 409. Do not store validation failures, and document when keys expire. `Idempotency-Key` is still an IETF draft, so keep the header name the project or provider uses.
- **Commit the stored response in the same transaction as the write it protects**, so a crash cannot leave one without the other. When the work calls another provider, pass that provider a key derived from yours.
- **Check a version when two people can edit the same record, as part of the write** (`UPDATE … WHERE id = ? AND version = ?`, then check the row count). Over HTTP, send a strong `ETag` and require `If-Match` on new endpoints: 412 on a mismatch, 428 when it is missing. A weak tag (`W/"…"`, the Express default) never matches. A version field in the body with 409 is fine where the project does that.

## Major — Rate limits, long work and streams

- **Limit every public endpoint by user or API key, and by IP for anonymous calls.** Login and reset endpoints follow [auth.md](auth.md), which needs both. Keep counters in a shared store when more than one instance runs, and set lower limits on calls that cost money or heavy work (export, search, AI, email, SMS). Read the client IP only from the entry your own proxy added, never the leftmost `X-Forwarded-For` value.
- **Return 202 with a status URL for work that outlasts a normal request**, and report failure at that URL, because 202 does not promise success.
- **Authenticate a server-sent event stream with a session cookie, or with a `fetch`-based client that sends the header**, because browser `EventSource` cannot set headers. Send a comment line about every 15 seconds, turn off proxy buffering, and stop the work when the client disconnects.
- **Give each stream event an `id:` and resume from `Last-Event-ID`, or resend the full state on connect.** The browser reconnects by itself, so events are otherwise lost silently.

## Major — Status codes

- **Never return a `200` response for errors** (`{ "success": false }`), which breaks monitoring and alerting. Pick the status from this table:

| Scenario | Code |
| --- | --- |
| Successful read | 200 |
| Resource created (add `Location` header) | 201 |
| Action with no response body | 204 |
| Malformed request or validation failure (return `details[]` with field paths). Keep 422 where the framework or project already uses it, as FastAPI does | 400 |
| Missing or invalid auth token (generic message) | 401 |
| Valid token, lacking permission on a resource whose existence is not secret | 403 |
| Resource not found, or not the caller's (same body as missing, never a 403 that leaks existence) | 404 |
| Duplicate or already exists (include the conflicting resource ID when there is one) | 409 |
| Disallowed method, unsupported `Accept`, oversize body, unsupported `Content-Type` | 405 / 406 / 413 / 415 |
| Business rule violation | 422 |
| Rate limit exceeded (add `Retry-After`) | 429 |
| Unhandled server error (generic body; log full detail server-side) | 500 |
