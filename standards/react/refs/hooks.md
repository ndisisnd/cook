---
last_reviewed: 2026-12-16
---
# React Hooks

Depth for reusable custom hooks and external subscriptions. Hook correctness rules (dependencies, cleanup, `useEffectEvent`, SSR storage) live in `SKILL.md`.

## Major — custom hooks and subscriptions

- **Use `useSyncExternalStore` for external subscriptions** (online status, `matchMedia`, window size, third-party stores) instead of `useState` plus an effect.
- **Define `subscribe` at module scope so its identity is stable**; an inline `subscribe` resubscribes every render.
- **`getSnapshot` must return a cached or primitive value.** A new object on each call loops forever.
- **Always pass `getServerSnapshot` when the component renders on the server.**
- **Inside a custom hook, wrap a callback the hook receives in `useEffectEvent`**, so callers may pass inline functions without resubscribing. Do not read the callback from a ref during render, and do not write `useLatest` or `usePrevious` ref helpers on React 19.2 or later.

```tsx
function useInterval(callback: () => void, delay: number | null) {
  const onTick = useEffectEvent(callback);
  useEffect(() => {
    if (delay === null) return;
    const id = setInterval(() => onTick(), delay);
    return () => clearInterval(id);
  }, [delay]);
}
```
