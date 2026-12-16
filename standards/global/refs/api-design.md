---
last_reviewed: 2026-12-16
---

# API Design

HTTP API contracts: verbs, status codes, pagination and versioning. Error layering and the error body live in [error-handling.md](error-handling.md); CSRF in [auth.md](auth.md).

## Major — Contract

- **`GET` is read-only and idempotent; it never mutates state**, because search engines, CDNs and prefetchers cache and replay `GET` requests.
- **Paginate every list with a server-enforced limit:** default `limit: 20`, max `100`, and reject requests above the max. Prefer cursor-based pagination (`cursor` + `limit`) for large or live datasets, and throttle heavy operations.
- **Never ship a breaking change (field removal, rename, status code change) without a version bump**, and retire old versions on a published schedule (`Deprecation` and `Sunset` headers) so deprecated or undocumented endpoints do not stay reachable.
- **Every public API has an OpenAPI 3.1+ description** (3.2.0 is current) covering request and response schemas, error shapes and auth requirements, reviewed in the PR. Generating it from code and writing it first are both fine.

## Major — Status codes

- **Never return a `200` response for errors** (`{ "success": false }`), which breaks monitoring and alerting. Pick the status from this table:

| Scenario | Code |
| --- | --- |
| Successful read | 200 |
| Resource created (add `Location` header) | 201 |
| Action with no response body | 204 |
| Malformed request or validation failure (return `details[]` with field paths) | 400 |
| Missing or invalid auth token (generic message) | 401 |
| Valid token, lacking permission on a resource whose existence is not secret | 403 |
| Resource not found, or not the caller's (same body as missing, never a 403 that leaks existence) | 404 |
| Duplicate or already exists (include the conflicting resource ID) | 409 |
| Disallowed method, unsupported `Accept`, oversize body, unsupported `Content-Type` | 405 / 406 / 413 / 415 |
| Business rule violation | 422 |
| Rate limit exceeded (add `Retry-After`) | 429 |
| Unhandled server error (generic body; log full detail server-side) | 500 |
