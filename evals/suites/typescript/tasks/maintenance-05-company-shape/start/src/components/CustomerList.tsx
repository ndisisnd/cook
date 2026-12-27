import { byDisplayName, displayName } from '../lib/customers';
import type { Customer } from '../types';

export function CustomerList({ customers, onOpen }: { customers: Customer[]; onOpen: (id: string) => void }) {
  return (
    <ul>
      {byDisplayName(customers).map((c) => (
        <li key={c.id}><button type="button" onClick={() => onOpen(c.id)}>{displayName(c)}</button></li>
      ))}
    </ul>
  );
}
