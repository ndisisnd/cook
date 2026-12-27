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
  return (
    <article>
      <h2>{customer.name}</h2>
      <a href={`mailto:${customer.email}`}>{customer.email}</a>
      {customer.address && (
        <p>
          {customer.address.street}, {customer.address.postcode} {customer.address.city}, {customer.address.country}
        </p>
      )}
    </article>
  );
}
