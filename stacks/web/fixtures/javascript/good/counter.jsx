import { useState } from 'react';

export function Counter({ label, initial = 0, onAdd }) {
  const [count, setCount] = useState(initial);

  return (
    <section>
      <p>{count > 0 ? `${label}: ${String(count)}` : null}</p>
      <button type="button" onClick={() => { setCount((c) => c + 1); onAdd?.(); }}>
        Add one
      </button>
    </section>
  );
}
