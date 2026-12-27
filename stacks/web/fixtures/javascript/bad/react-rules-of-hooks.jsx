// expect: lint react-hooks/rules-of-hooks
import { useState } from 'react';

export function Toggle({ enabled }) {
  if (enabled) {
    const [on] = useState(false);
    return <p>{String(on)}</p>;
  }
  return null;
}
