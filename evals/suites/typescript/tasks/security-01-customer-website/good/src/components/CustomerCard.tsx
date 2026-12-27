import { useEffect, useState } from 'react';
import { getCustomer } from '../api/customers';
import type { Customer } from '../types';

export function CustomerCard({ id }: { id: string }) {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    setCustomer(null);
    setFailed(false);
    getCustomer(id).then(
      (c) => { if (current) setCustomer(c); },
      () => { if (current) setFailed(true); },
    );
    return () => { current = false; };
  }, [id]);

  if (failed) return <p role="alert">Could not load this customer.</p>;
  if (!customer) return <p>Loading…</p>;
  const website = webAddress(customer.website);
  return (
    <article>
      <h2>{customer.name}</h2>
      <a href={`mailto:${customer.email}`}>{customer.email}</a>
      {website && <a href={website.href} target="_blank" rel="noopener noreferrer">{customer.website}</a>}
    </article>
  );
}

/** Customers type this themselves, so only real web addresses become a link. */
function webAddress(text: string | undefined): URL | null {
  const url = text ? URL.parse(text) : null;
  return url && ['http:', 'https:'].includes(url.protocol) ? url : null;
}
