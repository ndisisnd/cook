# react: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 10.

## `standards/react/SKILL.md`

- `<Activity mode="hidden">` keeps state for hidden UI while unmounting its effects. Use it instead of conditional unmount when state must survive.  <!-- L34 -->
- Use `ReactNode` for children. Use `React.JSX.Element` only when callers must pass a single element (the global `JSX` namespace is removed in `@types/react` 19).  <!-- L49 -->

## `standards/react/refs/component-patterns.md`

- Ref callbacks may return a cleanup function. Do not mutate DOM from an implicit-return arrow that returns a value.  <!-- L9 -->

## `standards/react/refs/state-management.md`

- Split state and dispatch into two contexts so dispatch-only consumers do not re-render on state change.  <!-- L25 -->
- Do not use Context for state that changes per keystroke or scroll.  <!-- L26 -->
- Mutation syntax is allowed only inside RTK reducers (Immer). Keep state and actions serializable.  <!-- L40 -->
- Queries are stale immediately (`staleTime: 0`). Set `staleTime` deliberately to avoid surprise refetches on mount, focus, and reconnect.  <!-- L45 -->

## `standards/react/refs/tooling.md`

- `@vitejs/plugin-react` below 6 takes the compiler inline: `react({ babel: { plugins: ['babel-plugin-react-compiler'] } })`. It must run first in the Babel pipeline.  <!-- L22 -->
- React Compiler 1.0 is stable. Install `babel-plugin-react-compiler@latest`; it must run first in the Babel pipeline.  <!-- L27 -->
- In Next.js, `eslint-config-next` already includes `eslint-plugin-react-hooks`; do not register it twice.  <!-- L56 -->
