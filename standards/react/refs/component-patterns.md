---
last_reviewed: 2026-12-16
---
# React Component Patterns

Decision rules for reusable component APIs in React 19.x. Basic component rules live in `SKILL.md`.

## Major — choosing a pattern

| Need | Use |
|---|---|
| Caller controls what renders in fixed regions | Slots: `ReactNode` props, not drilled data |
| Related parts share hidden state (tabs, accordion, menu) | Compound components over one context |
| Caller decides how each item renders | Render prop (`renderItem`) with a `getKey` prop |
| Caller changes the element | Polymorphic `as` prop typed with `React.ElementType` and `ComponentPropsWithoutRef<T>` |

- **Compound components throw from their context hook when used outside the parent.** Compose them with `Object.assign` or named exports.

## Major — accessible widgets

- **Custom widgets must meet the accessibility contract.** Accordions need expanded state and labelled regions. Dialogs need a focus trap, `Escape` to close, a title label, and focus return to the trigger. Menus and tabs need roving keyboard navigation and ARIA roles. Prefer proven accessible primitives over hand-rolled ones.
