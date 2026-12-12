// expect: lint react-hooks/rules-of-hooks
import { useState } from 'react';
import type { ReactNode } from 'react';

export function Toggle({ enabled }: { enabled: boolean }): ReactNode {
  if (enabled) {
    const [on] = useState(false);
    return <p>{String(on)}</p>;
  }
  return null;
}
