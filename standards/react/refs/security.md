---
last_reviewed: 2026-12-16
---
# React Security

Depth for third-party content and HTML sinks. The core client rules (DOMPurify, URL protocols, token storage, `postMessage`) live in `SKILL.md`. Generic rules: `global/refs/security.md`, `global/refs/auth.md`; Next.js wiring: `nextjs/refs/security.md`.

## Critical — third-party content

- **Untrusted iframes get `sandbox` with the fewest tokens.** Never combine `allow-scripts` and `allow-same-origin` for content served from your own origin, because the frame can then remove its own sandbox.
- **Third-party tags read only a first-party, sanitized data layer.** They get no DOM or URL-parameter access.

## Major — HTML and scripts

- **External `<script>` and `<link>` tags carry `integrity="sha384-…"` with `crossOrigin="anonymous"`** (also on `next/script`). Re-hash on every vendor version change.
- **Configure DOMPurify with `ALLOW_DATA_ATTR: false`.** For user HTML rendered in the page, also keep `SANITIZE_NAMED_PROPS: true` and forbid `id` and `name`, because a user-controlled `id` clobbers `window` and `document` globals. Never mutate HTML after sanitizing it.
