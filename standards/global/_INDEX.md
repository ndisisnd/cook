<!-- Concern index for the global skill. Routing lives in vocab/tag-vocabulary.json — single source. -->
# global Skills Index

## Load Order

1. Always load `<SKILLS>/global/SKILL.md` — universal rules apply to every code task.
2. Concern routing is owned by `vocab/tag-vocabulary.json`: each tag whose
   `routes_to` is `concern:<name>` loads `refs/<name>.md`. Run
   `python3 scripts/cook_cache.py classify` (or match the vocab aliases) —
   there is no keyword table here to scan.

The concern shelf is exactly: `refs/api-design.md`, `refs/error-handling.md`,
`refs/security.md`, `refs/auth.md`, `refs/crypto.md`, `refs/cicd.md`, `refs/ai.md`,
`refs/monitoring.md`, `refs/feature-flags.md`, `refs/event-tracking.md`, `refs/integrations.md`.

## Notes

- Edit routing in the vocab only. `refs/ai.md` (apps that call AI models) needs a `concern:ai` vocab tag.
- `feature-flags` and `event-tracking` also load when a touched file uses a flag or analytics
  SDK (`sdk_concerns` in `scripts/cook_route.py`). Never add the bare words `flag`, `event`,
  `track` or `analytics` as aliases.
- `api-design` and `integrations` also load from file names and precise wording (`api_concerns`
  and `api_prose` in `scripts/cook_route.py`). Never add the bare words `route`, `router`,
  `controller`, `handler`, `retry`, `stream` or `express` as aliases.
