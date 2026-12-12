import { useState } from 'react';
import type { ReactNode } from 'react';

interface CounterProps {
  label: string;
  initial?: number;
  children?: ReactNode;
}

export function Counter({ label, initial = 0, children }: CounterProps): ReactNode {
  const [count, setCount] = useState(initial);

  return (
    <section>
      <p>{count > 0 ? `${label}: ${String(count)}` : null}</p>
      <button type="button" onClick={() => { setCount((c) => c + 1); }}>
        Add one
      </button>
      {children}
    </section>
  );
}
