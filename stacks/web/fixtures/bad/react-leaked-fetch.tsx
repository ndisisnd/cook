// expect: lint @eslint-react/web-api-no-leaked-fetch
import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';

export function Profile({ id }: { id: string }): ReactNode {
  const [name, setName] = useState('');
  useEffect(() => {
    void fetch(`/api/users/${id}`).then(async (response) => {
      const body: unknown = await response.json();
      setName(typeof body === 'string' ? body : '');
    });
  }, [id]);
  return <p>{name}</p>;
}
