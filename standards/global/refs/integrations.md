---
last_reviewed: 2026-12-27
---

# Webhooks and Outbound Calls

Receiving and sending webhooks, and calling other services without losing or repeating work. Limits and idempotency keys on your own endpoints are in [api-design.md](api-design.md).

## Critical — Receiving webhooks

- **Verify the signature over the raw request body before parsing it**, with the provider's library where one exists, because re-serialized JSON no longer matches. Reject every request when the secret is missing or empty.
- **Exempt the webhook route from CSRF and login checks, never from the signature check.** The provider has no session.
- **Reject old timestamps when the provider signs one** (Stripe, Slack, Standard Webhooks; 5 minutes is common). GitHub and Shopify document none, so there the delivery ID is the replay guard.
- **Save the event ID and its payload in one write, under a unique constraint, before answering 2xx.** An ID saved without its work makes the provider's retry look like a duplicate, and the event is lost. Answer a repeat with 2xx, and let a worker pick up rows still pending.
- **Mark the event done in the same transaction as its database changes.** For an outside action (email, another API), pass an idempotency key made from the event ID.
- **Deduplicate on the ID the provider documents for it** (Shopify: the webhook ID header, not the event ID), and keep it longer than the provider can resend, which is days, not minutes.

## Major — Receiving webhooks

- **Answer within the provider's deadline and do the work in the background** (Slack allows 3 seconds, Shopify 5, GitHub 10). Register the final URL, because most providers count a redirect as a failure.
- **Never assume events arrive in order.** Fetch the current object, or compare a version, before overwriting newer state.
- **Reconcile on a schedule when a missed event matters.** Delivery is not guaranteed, and GitHub never retries on its own.

## Major — Sending webhooks

- **Write the event to an outbox table in the same transaction as the change, and send from there**, so a crash neither loses it nor announces a change that rolled back.
- **Sign the ID, timestamp and body together, with a separate secret per endpoint**, following Standard Webhooks unless the project has a scheme. Keep the ID the same on every retry, and sign with both secrets while a customer rotates one.
- **Retry with backoff over days, then stop and tell the customer.** Disable the endpoint on 410.
- **Treat customer URLs as hostile:** do not follow redirects, and check the resolved address on every attempt ([security.md](security.md), arbitrary targets).

## Major — Calling other services

- **Set a timeout on every call and one deadline for the whole operation, retries included.** Some SDKs default to 10 minutes per attempt.
- **Retry only when repeating is safe:** `GET`, `PUT` and `DELETE`, or a `POST` with an idempotency key the provider supports. A timeout or a 500 does not prove that nothing happened.
- **Create the idempotency key once, save it before the first attempt, and reuse it with the same parameters.** If the result is still unknown when the key expires, look it up instead of sending again.
- **Retry connection errors, timeouts, 408, 429, 500, 502, 503 and 504, unless the provider says otherwise.** Never retry other 4xx, or a 429 that means the quota is used up.
- **Use exponential backoff with jitter, about three attempts while someone waits, and honour `Retry-After`** (seconds or a date). If that wait passes your deadline, fail now.
- **Retry in one layer only.** The OpenAI, Anthropic, Stripe and AWS SDKs already retry: configure theirs instead of adding a loop.
