// expect: lint react-hooks/refs
import { useRef } from 'react';
import type { ReactNode } from 'react';

export function Renders(): ReactNode {
  const renders = useRef(0);
  renders.current += 1;
  return <p>{renders.current}</p>;
}
