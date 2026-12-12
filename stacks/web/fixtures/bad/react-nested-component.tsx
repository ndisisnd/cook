// expect: lint @eslint-react/no-nested-component-definitions
import type { ReactNode } from 'react';

export function List({ items }: { items: readonly string[] }): ReactNode {
  function Item({ text }: { text: string }): ReactNode {
    return <li>{text}</li>;
  }
  return <ul>{items.map((text) => <Item key={text} text={text} />)}</ul>;
}
