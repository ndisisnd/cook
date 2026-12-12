// expect: lint react-hooks/exhaustive-deps
import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';

export function Title({ name }: { name: string }): ReactNode {
  const [title, setTitle] = useState('');
  useEffect(() => {
    document.title = `${title} ${name}`;
  }, [title]);
  return <button type="button" onClick={() => { setTitle('x'); }}>Set</button>;
}
