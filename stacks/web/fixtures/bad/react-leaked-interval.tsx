// expect: lint @eslint-react/web-api-no-leaked-interval
import { useEffect } from 'react';
import type { ReactNode } from 'react';

export function Ticker({ onTick }: { onTick: () => void }): ReactNode {
  useEffect(() => {
    setInterval(onTick, 1000);
  }, [onTick]);
  return null;
}
