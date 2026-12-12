// expect: lint react-hooks/set-state-in-effect
import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';

export function FullName({ first, last }: { first: string; last: string }): ReactNode {
  const [full, setFull] = useState('');
  useEffect(() => {
    setFull(`${first} ${last}`);
  }, [first, last]);
  return <p>{full}</p>;
}
