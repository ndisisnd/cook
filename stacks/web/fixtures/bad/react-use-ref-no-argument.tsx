// expect: typecheck TS2554
import { useRef } from 'react';
import type { ReactNode } from 'react';

export function Timer(): ReactNode {
  const id = useRef<number>();
  return <p>{typeof id}</p>;
}
