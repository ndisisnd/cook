// expect: lint react-hooks/immutability
import type { ReactNode } from 'react';

interface Item {
  done: boolean;
}

export function Done({ item }: { item: Item }): ReactNode {
  item.done = true;
  return <p>{String(item.done)}</p>;
}
