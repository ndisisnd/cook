// expect: lint jsx-a11y-x/click-events-have-key-events + lint jsx-a11y-x/no-static-element-interactions
import type { ReactNode } from 'react';

export function Card({ onOpen }: { onOpen: () => void }): ReactNode {
  return <div onClick={onOpen}>Open</div>;
}
