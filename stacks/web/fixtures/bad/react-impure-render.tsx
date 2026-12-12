// expect: lint react-hooks/purity
import type { ReactNode } from 'react';

export function Clock(): ReactNode {
  const now = Date.now();
  return <p>{now}</p>;
}
