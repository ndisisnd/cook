---
last_reviewed: 2026-12-16
---

# TypeScript Validation Patterns

TypeScript-specific traps when parsing untrusted data, with Zod 4. The rules for injection, secrets and access control live in `global/SKILL.md`, and JWT and session rules in `global/refs/auth.md`.

## Major — Parsing and lookups

- **Use the top-level format schemas (`z.email()`, `z.url()`, `z.uuid()`).** The `z.string().email()` forms are deprecated in Zod 4.
- **Use `z.flattenError(err)` for field errors** (`z.treeifyError(err)` for nested schemas). `err.flatten()` is deprecated.
- **Query strings are not always strings:** `?foo=bar` is a string, `?foo=bar&foo=baz` an array, `?foo[bar]=baz` an object. Schema-validate the type; never assume a string.
- **Never look up a role or permission by raw index without a deny-by-default fallback.** A role from a token or database may not match the type, and a plain index lookup returns inherited members for `'constructor'` or `'__proto__'`, so check `Object.hasOwn(rolePermissions, role)` and deny an unknown role.
- **Escape user text before building a regex with `RegExp.escape`** (ES2025, Node 24+), and cap input length before matching.
