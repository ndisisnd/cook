<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# nextjs Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **nextjs** | `app/**/*.tsx`, `src/app/**/*.tsx`, `app/**/*.jsx`, `src/app/**/*.jsx`, `proxy.ts`, `next.config.ts` | App Router, Server Component, Client Component, use client, hydration, middleware |
| nextjs → app-router ref | `app/**/layout.tsx`, `app/**/error.tsx`, `app/**/route.ts`, `src/app/**/route.ts`, `proxy.ts`, `middleware.ts` | App Router, layout.tsx, root layout, nested layout, Route Group, parallel routes, intercepting routes, async params, proxy.ts, forbidden(), unauthorized(), after(), standalone, i18n, locale, next-intl |
| nextjs → pages-router ref | `pages/**/*.tsx`, `pages/**/*.ts` | Pages Router, getServerSideProps, getStaticProps, _app, _document |
| nextjs → rendering-and-caching ref | — | generateStaticParams, PPR, streaming, revalidateTag, revalidatePath, Data Cache, Router Cache, use cache, unstable_cache, cacheLife, cacheTag, force-cache, no-store |
| nextjs → security ref | `proxy.ts`, `middleware.ts` | CSP, CSRF, session, cookie |
| nextjs → styling-and-optimization ref | `app/**/*.css`, `src/app/**/*.css`, `app/**/layout.tsx` | next/image, next/font, Core Web Vitals |
| nextjs → testing ref | `app/**/*.test.{ts,tsx}`, `src/app/**/*.test.{ts,tsx}`, `content:next/jest`, `content:@next/playwright` | playwright |
| nextjs → tooling ref | `next.config.js`, `next.config.ts` | turbopack, standalone, codemod, next upgrade |

> Load `<SKILLS>/nextjs/SKILL.md` for any matched Next.js file or keyword. It covers the patch floor, Server Action and Route Handler security, the data boundary (Critical), the cache model, components, data access and App Router conventions (Major).
>
> Load `<SKILLS>/nextjs/refs/pages-router.md` instead of applying App Router rules when the project uses `pages/` only.
>
> Load a `refs/*.md` file only when its keyword (or its narrow file pattern) matches the current task. Rows marked `—` route by keyword only. File patterns stay inside `app/`, `src/app/` and Next.js config files, so a CSS or test file elsewhere does not pull Next.js refs.
