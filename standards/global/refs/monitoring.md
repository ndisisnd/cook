---
last_reviewed: 2026-12-23
---

# Error Monitoring

Rules for tools that send errors, traces and logs to a monitoring service: vendor-neutral rules first at each level, then Sentry. What must never be logged is in `SKILL.md`, and audit logging is in [error-handling.md](error-handling.md).

## Critical — What leaves the app

- **State the data-collection policy explicitly, and review it again on every SDK upgrade.** Defaults change between versions, so an upgrade with no code change can start sending request bodies, user identity or AI prompts.
- **Scrub inside the SDK, before the data is sent, in the hook for each data type.** Errors, spans and logs usually pass through separate hooks, so a scrubber on errors alone leaves the others untouched. Server-side scrubbing only limits what the vendor stores.
- **Identify users by an internal ID, never by email or name.** Data you attach yourself is sent whatever the collection settings say.

## Critical — Sentry data collection

- **Set every category of `dataCollection` (JavaScript) or `data_collection` (Python); never leave it unset on a new major version, and never set only one field.** Every category you omit falls back to a permissive default that can include user identity, request bodies, query data and AI content.
  - JavaScript 11 and Python 3 apply those defaults even when the option is absent.
  - JavaScript 10.57+ and Python 2.70+ apply them as soon as the option is present, so `dataCollection: {}` already collects more than `sendDefaultPii: false` did.
- **Do not write `sendDefaultPii` on JavaScript 11 or `send_default_pii` on Python 3.** Both options were removed, so replace them with a full policy when you upgrade.
- **On JavaScript 11.26+, check the policy with `satisfies ExhaustiveDataCollection`.** The build then fails when an SDK update adds a category, instead of collecting it silently. Start from a strict policy like this one, and open a category only when someone needs it:

```ts
dataCollection: {
  userInfo: false, cookies: false, httpHeaders: false, httpBodies: [], urlQueryParams: false,
  graphQL: { document: false, variables: false }, databaseQueryData: false, queues: false,
  genAI: { inputs: false, outputs: false }, mcp: { inputs: false, outputs: false },
  stackFrameVariables: false, frameContextLines: 5,
} satisfies ExhaustiveDataCollection,
```

- **Move the scrubbing code when you upgrade, because the old hooks stop running.**
  - JavaScript 11: `beforeSendTransaction` and `ignoreTransactions` do nothing by default. Scrub in `beforeSendSpan`, and drop spans with `ignoreSpans`.
  - Python 3: `before_send_transaction` and `event_scrubber` were removed. Use `before_send_span`, `ignore_spans` and `before_send`. Local variables are no longer scrubbed, so set `stack_frame_variables` to `{"mode": "denylist"}`, or to `False` to send none.
- **Do not rely on Sentry's built-in scrubbing alone.** It matches key names such as `password` and `token`, so it misses a secret inside a message or under an ordinary key. Scrub with `beforeSend` for errors, `beforeSendSpan` for spans and `beforeSendLog` for logs (Python: `before_send`, `before_send_span`, `before_send_log`). `dataCollection` does not cover Session Replay, which has its own masking options, or anything passed to `setUser()`.
- **On mobile, follow the installed SDK's own option.** At the time of `last_reviewed`, Apple, React Native and Flutter use `sendDefaultPii`, which is off by default; leave it off. Android 8.58+ also has `dataCollection`: configuring any field makes the SDK ignore `sendDefaultPii` and apply permissive defaults to the rest, so set every field there too.

## Critical — Sentry credentials

- **Keep `SENTRY_AUTH_TOKEN` in CI or build secrets only, and use an organization token, not a personal one.** Never give it a public prefix such as `NEXT_PUBLIC_`, which exposes the value to the browser. The DSN is a different value, and client code needs it.

## Major — Capturing and sampling

- **Give each error exactly one owner: either rethrow it or capture it, never both.** An error captured at several layers shows up as duplicates. The layer that captures it then returns an explicit failure, not a value that looks like success.
- **Set the release and environment explicitly, with the same values at build time and at runtime.** Mismatched values can break source-map lookup, release tracking and alert filters.
- **Keep error sampling at 100%, and choose the trace sampling rate on purpose.** A lower error rate drops errors at random, including rare ones. Do not copy a trace rate of `1.0` from a quick-start into production.

## Major — Sentry setup

- **In Python, check the major version before you pair `logging.error()` with a capture call.** In 2.x, `logging.error()` already creates an error event, so capturing as well reports it twice. In 3.x it creates one only when `LoggingIntegration` sets `event_level`.
- **In Next.js 15+ (`@sentry/nextjs` 8.28+), export `onRequestError = Sentry.captureRequestError` from `instrumentation.ts`.** Also call `captureException` in every `error.tsx` and in `global-error.tsx`, because an error boundary hides the error from Sentry.
- **In Next.js, let the Sentry build plugin create, upload and delete the source maps.** Do not set `productionBrowserSourceMaps` yourself: under Turbopack, the client source maps then stay in the public build. If the project needs that setting, also set `sourcemaps.delete: true` (11.18+).
- **When you upgrade the Next.js SDK to version 11 on Vercel, update every alert and dashboard that filters on environment.** The default names changed from `vercel-production` and `vercel-preview` to `production` and `preview`. Setting `environment` explicitly avoids the change.
- **In serverless code, use the platform's Sentry SDK or wrapper where one exists.** The AWS Lambda wrapper for JavaScript flushes events for you. Call `await Sentry.flush(2000)` only in a handler no wrapper covers, and never call `Sentry.close()` per request, because it disables the client.
