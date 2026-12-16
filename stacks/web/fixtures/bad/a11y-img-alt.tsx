// expect: lint jsx-a11y-x/alt-text
import type { ReactNode } from 'react';

export function Avatar({ src }: { src: string }): ReactNode {
  return <img src={src} />;
}
