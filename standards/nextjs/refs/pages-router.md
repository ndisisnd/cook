---
last_reviewed: 2026-12-16
---

# Pages Router

Legacy `pages/` apps only. Shared rules that still apply: the patch floor, Route Handler security and the data boundary in `SKILL.md`.

## Major — Pages Router

- **Never add App Router features (`'use client'`, Server Actions, `'use cache'`, async page components) to a Pages Router project.**
- **Fetch with `getServerSideProps` (request time) or `getStaticProps` plus `getStaticPaths` (build time)**, calling services or the DB directly (never your own `/api` routes from SSR or SSG hooks), and type props with `InferGetServerSidePropsType<typeof getServerSideProps>`.
- **Navigate with `useRouter()` from `next/router`, not `next/navigation`.** Put metadata in `next/head`, not `_document.tsx`.
- **API Routes live in `pages/api/`.** Return consistent status codes and JSON error shapes.
- **Next 16 needs Node 20.9+ and drops AMP, `serverRuntimeConfig` / `publicRuntimeConfig`, and `next lint`.** Use env vars and the ESLint CLI directly.
