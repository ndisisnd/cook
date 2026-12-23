<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# cloudflare Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **cloudflare** | `**/wrangler.toml`, `**/wrangler.json`, `**/wrangler.jsonc`, `**/wrangler.config.ts`, `**/cloudflare.config.ts` | cloudflare worker, cloudflare workers, wrangler, durable object, durable objects, workers kv, cloudflare kv, cloudflare d1, cloudflare r2, cloudflare queues, kv namespace, d1 database, r2 bucket, miniflare |

> Load `<SKILLS>/cloudflare/SKILL.md` for Workers, KV, D1, R2, Queues and Durable Objects. It also loads for a `.ts` or `.js` file whose nearest package folder holds one of the config files above (`cook_route.touches_cloudflare`). DNS, WAF and Zero Trust are not covered.
> A D1 migration is a SQLite migration: load `<SKILLS>/database/refs/sqlite.md` too.
