import { useEffect, useState } from 'react';
import { getCustomer } from '../api/customers';
import type { Address, Customer } from '../types';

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
  const address = customer.address && addressLine(customer.address);
  return (
    <article>
      <h2>{customer.name}</h2>
      <a href={`mailto:${customer.email}`}>{customer.email}</a>
      {address && <p>{address}</p>}
    </article>
  );
}

function addressLine({ street, postcode, city, country }: Address): string {
  const place = [postcode, city].map((part) => part?.trim()).filter(Boolean).join(' ');
  return [street?.trim(), place, country?.trim()].filter(Boolean).join(', ');
}
