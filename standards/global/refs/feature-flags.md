---
last_reviewed: 2026-12-23
---
# Feature Flags and Experiments
Rules for code that reads a feature flag or runs an experiment, with any vendor or a home-made flag. Keep the SDK the project already uses: do not migrate it or add OpenFeature unless asked. Analytics events are covered in [event-tracking.md](event-tracking.md).

## Critical — Access and exposure
- **Enforce access on the server with the normal authorization check, even when a flag hides the UI.** A flag may narrow access, never grant it. A flag for a paid plan is fine as long as the server also checks that the customer is entitled to the feature.
- **Use the secret server key only in server code, and the vendor's client key in browsers and mobile apps.** The server key can usually read every flag and its targeting rules.
- **Treat everything a client receives as public, including flag names and values.** Send evaluated values for the current user instead of the rules. Some SDKs download the rules to the browser by default, so use the vendor's remote evaluation, or keep secrets and personal data out of the rules.

## Critical — Defaults and loading
- **Give every flag a default that is safe when the provider is down.** Use the old behaviour for a release flag, the working state for a kill switch, and the more restrictive state for anything that limits access. Without a default, SDKs differ: some return `undefined`, `null` or `false`, and some throw. A provider outage must not stop the app from starting.
- **Do not treat "not loaded yet" as "off" on the client.** Wait for the SDK's ready signal with a time limit, or start the client with values from the server. Some SDKs return `false` or your default before loading, so check readiness and not only the value.

## Major — Consistent values
- **Assign users by one stable ID, and never by a session ID or a random value per request.** If the flag also applies before login, use a saved device or visitor ID and keep using it after login. Switching to the user ID at login can move the person to another variant.
- **On server-rendered pages, evaluate the flag once on the server and pass the value down.** Evaluating it again during hydration can cause a mismatch or a visible flicker. Experiments need extra care, as described below.

## Major — Experiments
- **Record an exposure only when the person actually reaches the variant.** Many SDKs log the exposure when code reads the flag, so a read at the top of a page can count people who never saw the change. Check eligibility first, then read the flag where the variant is shown. If the server must choose the variant early, turn off automatic logging for that read, if the SDK allows it, and log the exposure when the variant is shown.
- **Log exposures for every variant, including control, and with the value that was actually shown.** Check how the project's SDK logs exposures, and do not send your own event for a read that it already logs.
- **Do not change the ID, the split between variants or the targeting while an experiment runs.** People can switch groups, which makes the results unreliable. Start a new run instead. Raising the overall rollout is usually safe, but check the vendor's docs first.

## Major — Testing and cleanup
- **Test each flag on, off, and with the provider unavailable.** Inject the values instead of calling the live provider. You do not need to test every combination of flags.
- **Give every temporary flag an owner and a removal date, and read it through one function.** When the rollout is finished, delete the flag, the losing branch and that branch's tests together.
